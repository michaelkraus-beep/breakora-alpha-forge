import math
import asyncio
import numpy as np
import pandas as pd
import optuna
from optuna.samplers import TPESampler
from scipy.stats import ks_2samp
from typing import Type, Dict, Any, List, Tuple
from datetime import datetime
from loguru import logger

from .strategies.base import BaseWFStrategy, WFStrategyConfig, Signal
from ..data.parquet_store import load_ohlcv
from ..execution import ExecutionConfig, calculate_dynamic_slippage

class WalkForwardEngine:
    def __init__(self, symbol: str, timeframe: str, start_ms: int, end_ms: int,
                 initial_capital: float = 10000.0,
                 train_months: int = 12, test_months: int = 3,
                 maker_fee: float = 0.001, taker_fee: float = 0.001,
                 slippage_bps: float = 1.0, market_type: str = 'spot',
                 position_size_pct: float = 0.1):
        self.symbol = symbol
        self.timeframe = timeframe
        self.start_ms = start_ms
        self.end_ms = end_ms
        self.initial_capital = initial_capital
        self.train_months = train_months
        self.test_months = test_months
        self.position_size_pct = position_size_pct
        self.execution_config = ExecutionConfig(
            maker_fee=maker_fee,
            taker_fee=taker_fee,
            slippage_base_bps=slippage_bps,
            market_type=market_type
        )
        
    async def load_data(self) -> pd.DataFrame:
        df = await load_ohlcv(self.symbol, self.timeframe, self.start_ms, self.end_ms)
        if df.empty:
            raise ValueError("No data loaded for Walk-Forward Engine")
            
        # Ensure timestamp is int
        df['timestamp'] = df['timestamp'].astype(int)
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # Proper 14-period True Range (matching main engine)
        if 'atr' not in df.columns:
            prev_close = df['close'].shift(1)
            tr = pd.concat([
                df['high'] - df['low'],
                (df['high'] - prev_close).abs(),
                (df['low'] - prev_close).abs()
            ], axis=1).max(axis=1)
            df['atr'] = tr.rolling(window=14, min_periods=1).mean()
            
        return df

    def get_folds(self, df: pd.DataFrame) -> List[Dict[str, pd.DataFrame]]:
        """Splits data into overlapping train and sequential test windows."""
        folds = []
        df_sorted = df.sort_values('datetime').reset_index(drop=True)
        
        if len(df_sorted) == 0:
            return folds
            
        # Get purely date-based folding
        min_date = df_sorted['datetime'].min()
        max_date = df_sorted['datetime'].max()
        
        current_train_start = min_date
        
        while True:
            train_end = current_train_start + pd.DateOffset(months=self.train_months)
            test_end = train_end + pd.DateOffset(months=self.test_months)
            
            if train_end >= max_date:
                break
                
            train_mask = (df_sorted['datetime'] >= current_train_start) & (df_sorted['datetime'] < train_end)
            test_mask = (df_sorted['datetime'] >= train_end) & (df_sorted['datetime'] < test_end)
            
            train_df = df_sorted[train_mask]
            test_df = df_sorted[test_mask]
            
            # If test is empty or train is too small (e.g. at the edge of the dataset)
            if len(test_df) == 0:
                break
                
            folds.append({
                "train": train_df,
                "test": test_df,
                "train_start": current_train_start,
                "train_end": train_end,
                "test_end": test_end
            })
            
            # Roll forward by test_months
            current_train_start += pd.DateOffset(months=self.test_months)
            
        return folds

    def run_vectorized_backtest(self, df: pd.DataFrame, strategy_class: Type[BaseWFStrategy], params: dict) -> Dict[str, Any]:
        """Runs a fast vectorized backtest for Optuna and out-of-sample evaluation."""
        if len(df) == 0:
            return {"sharpe": 0.0, "total_return": 0.0, "equity_curve": pd.Series()}
            
        config = WFStrategyConfig(name="wf_temp", params=params)
        strategy = strategy_class(config)
        
        # 1. Indicator Calculation (Vectorized over this specific fold slice)
        # Note: In a truly strictly causal system, precalc over whole df is OK for Optuna if we prove it doesn't leak. 
        # But slicing df per fold guarantees absolute zero look-ahead from future folds into this train fold.
        indicators = strategy.calculate_indicators(df)
        
        # 2. Get Signals (Vectorized approximation)
        # We need to simulate the signal generation. To make it purely vectorized, we'd need
        # strategy to output a signal series, but the interface mandates `generate_signal(row)`.
        # We will loop for signal generation, but compile it fast.
        
        signals = np.zeros(len(indicators))
        for i in range(len(indicators)):
            sig = strategy.generate_signal(indicators, i)
            signals[i] = sig.value
            
        # 3. Positions and Returns
        # Simulate simple execution on the next bar's OPEN (shift by 1)
        # Position is simply the signal (1 for Long, -1 for Short, 0 for Flat)
        positions = pd.Series(signals).shift(1).fillna(0)
        
        # Price returns from Open to Next Open
        opens = df['open'].values
        open_returns = np.zeros(len(opens))
        open_returns[1:] = (opens[1:] - opens[:-1]) / opens[:-1]
        
        # Trade execution points
        trades = positions.diff().fillna(0)
        
        # Integrate true dynamic slippage from execution logic
        base_fee = self.execution_config.taker_fee
        base_slip = self.execution_config.slippage_base_bps / 10000.0
        
        # Order size based on position_size_pct
        order_usd = np.abs(trades) * (self.initial_capital * self.position_size_pct)
        
        # Protect against missing volume fields
        if 'quote_volume' in df.columns:
            vol_usd = df['quote_volume'].values
        elif 'volume' in df.columns:
            vol_usd = df['volume'].values * df['close'].values
        else:
            vol_usd = np.ones(len(df)) * 1e9 # Prevent div by zero 

        atr = df['atr'].values
        price = df['open'].values
        pi = self.execution_config.permanent_impact_coeff

        # Square Root Impact Law: Impact = σ * π * √(Q/V)
        sigma = np.where(price > 0, atr / price, 0)
        q_over_v = np.where(vol_usd > 0, order_usd / vol_usd, 0)
        market_impact = sigma * pi * np.sqrt(q_over_v)

        slippage_frac = base_slip + market_impact
        transaction_cost_pct = base_fee + slippage_frac
        
        costs = np.abs(trades) * transaction_cost_pct
        
        # Net strategy return per bar
        strat_returns = (positions.values * open_returns) - costs.values
        
        # Calculate Equity
        # We use simple compounding
        equity_curve = self.initial_capital * np.cumprod(1 + strat_returns)
        
        # Metrics
        daily_returns = pd.Series(strat_returns).groupby(df['datetime'].dt.date).sum()
        
        sharpe = 0.0
        if len(daily_returns) > 1 and daily_returns.std() != 0:
            sharpe = (daily_returns.mean() / daily_returns.std()) * math.sqrt(365)
            
        total_return = (equity_curve[-1] - self.initial_capital) / self.initial_capital if len(equity_curve) > 0 else 0
        
        return {
            "sharpe": sharpe,
            "total_return": total_return,
            "equity_curve": pd.Series(equity_curve, index=df['datetime']),
            "returns": strat_returns
        }

    async def optimize_fold(self, train_df: pd.DataFrame, strategy_class: Type[BaseWFStrategy], n_trials: int = 50) -> dict:
        """Runs Optuna optimization for a single fold."""
        
        def objective(trial: optuna.Trial) -> float:
            # Yield to event loop to avoid CPU max-out (as requested in Prompt Contract)
            # Actually, objective in optuna isn't async by default. We'll do a synchronous sleep.
            # But asyncio.sleep is better if we run it in an executor. We'll use time.sleep for now.
            import time
            time.sleep(0.001) 
            
            params = strategy_class.define_params(trial)
            result = self.run_vectorized_backtest(train_df, strategy_class, params)
            
            # We optimize for Sharpe
            return result["sharpe"]

        # CPU Throttling: n_jobs=1 prevents multi-core lockups
        study = optuna.create_study(direction="maximize", sampler=TPESampler(seed=42))
        
        # Run optimize in an executor to avoid blocking the main async loop entirely
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: study.optimize(objective, n_trials=n_trials, n_jobs=1))
        
        return study.best_params

    @staticmethod
    def _annualize_return(total_return: float, n_bars: int, bars_per_year: float = 525600) -> float:
        """Annualize a total return given bar count. Default assumes 1m bars (365d * 24h * 60m)."""
        if n_bars <= 0 or total_return <= -1:
            return 0.0
        years = n_bars / bars_per_year
        if years <= 0:
            return 0.0
        return ((1 + total_return) ** (1 / years)) - 1

    @staticmethod
    def _classify_diagnosis(wfe_values: list[float]) -> dict:
        """
        Diagnose strategy health from WFE across folds.
        - Robust: WFE > 0.6 consistently
        - Regime Shift: WFE varies wildly (std > 0.4) or drops in specific folds
        - Flawed Implementation: WFE < 0.3 across all folds (overfitting)
        """
        if not wfe_values:
            return {"diagnosis": "insufficient_data", "confidence": 0.0}
        
        arr = np.array(wfe_values)
        mean_wfe = float(np.mean(arr))
        std_wfe = float(np.std(arr))
        
        if mean_wfe >= 0.6 and std_wfe < 0.4:
            return {"diagnosis": "robust", "mean_wfe": mean_wfe, "std_wfe": std_wfe,
                    "label": "Robust Strategy", "color": "#00FF88"}
        elif std_wfe >= 0.4 or (mean_wfe >= 0.3 and std_wfe >= 0.25):
            return {"diagnosis": "regime_shift", "mean_wfe": mean_wfe, "std_wfe": std_wfe,
                    "label": "Regime Shift Detected", "color": "#F5A623"}
        else:
            return {"diagnosis": "flawed", "mean_wfe": mean_wfe, "std_wfe": std_wfe,
                    "label": "Flawed Implementation (Overfitting)", "color": "#FF4B5C"}

    async def run_walk_forward(self, strategy_class: Type[BaseWFStrategy], n_trials: int = 50) -> Dict[str, Any]:
        """Main entry point. Folds data, optimizes Train, simulates Test, stitches returns."""
        df = await self.load_data()
        folds = self.get_folds(df)
        
        all_oos_returns = []
        all_oos_equity = []
        all_is_returns = []
        fold_logs = []
        wfe_values = []
        
        current_capital = self.initial_capital
        
        for i, fold in enumerate(folds):
            logger.info(f"WF Fold {i+1}/{len(folds)}: Train {fold['train_start'].date()} -> {fold['train_end'].date()}")
            
            # 1. In-Sample Optimization
            best_params = await self.optimize_fold(fold['train'], strategy_class, n_trials)
            
            # 2. In-Sample result with best params (for WFE calculation)
            is_result = self.run_vectorized_backtest(fold['train'], strategy_class, best_params)
            
            # 3. Out-of-Sample Validation
            logger.info(f"OOS Test {fold['train_end'].date()} -> {fold['test_end'].date()} w/ {best_params}")
            
            original_cap = self.initial_capital
            self.initial_capital = current_capital
            oos_result = self.run_vectorized_backtest(fold['test'], strategy_class, best_params)
            self.initial_capital = original_cap
            
            # 4. Walk-Forward Efficiency: WFE = annualized(OOS) / annualized(IS)
            is_ann = self._annualize_return(is_result['total_return'], len(fold['train']))
            oos_ann = self._annualize_return(oos_result['total_return'], len(fold['test']))
            wfe = oos_ann / is_ann if is_ann != 0 else 0.0
            wfe_values.append(wfe)
            
            # 5. KS Drift Test: compare IS vs OOS return distributions
            is_returns = np.array(is_result['returns'])
            oos_returns_arr = np.array(oos_result['returns'])
            ks_stat, ks_pval = 0.0, 1.0
            if len(is_returns) > 30 and len(oos_returns_arr) > 30:
                ks_stat, ks_pval = ks_2samp(is_returns[is_returns != 0], oos_returns_arr[oos_returns_arr != 0])
            
            # Stitch returns
            all_is_returns.extend(is_result['returns'])
            all_oos_returns.extend(oos_result['returns'])
            
            if len(oos_result['equity_curve']) > 0:
                current_capital = oos_result['equity_curve'].iloc[-1]
                all_oos_equity.extend(oos_result['equity_curve'].tolist())
                
            fold_logs.append({
                "fold": i + 1,
                "train_start": str(fold['train_start'].date()),
                "train_end": str(fold['train_end'].date()),
                "test_end": str(fold['test_end'].date()),
                "best_params": best_params,
                "is_sharpe": is_result['sharpe'],
                "is_return": is_result['total_return'],
                "oos_sharpe": oos_result['sharpe'],
                "oos_return": oos_result['total_return'],
                "wfe": round(wfe, 4),
                "ks_statistic": round(ks_stat, 4),
                "ks_p_value": round(ks_pval, 4),
                "distribution_drifted": ks_pval < 0.05
            })
            
        # Compile global stats
        global_returns = np.array(all_oos_returns)
        global_equity = self.initial_capital * np.cumprod(1 + global_returns)
        
        daily_returns = pd.Series(global_returns).groupby(np.arange(len(global_returns)) // 1440).sum()
        
        global_sharpe = 0.0
        if len(daily_returns) > 1 and daily_returns.std() != 0:
            global_sharpe = (daily_returns.mean() / daily_returns.std()) * math.sqrt(365)
        
        # Diagnostic classification
        diagnosis = self._classify_diagnosis(wfe_values)
            
        # IS Equity Compounding
        is_eq = self.initial_capital * np.cumprod(1 + np.array(all_is_returns))
        
        return {
            "global_equity": all_oos_equity,
            "global_is_equity": is_eq.tolist(),
            "global_returns": all_oos_returns,
            "global_sharpe": global_sharpe,
            "total_return": (current_capital - self.initial_capital) / self.initial_capital,
            "fold_logs": fold_logs,
            "diagnosis": diagnosis,
            "wfe_summary": {
                "values": [round(w, 4) for w in wfe_values],
                "mean": round(float(np.mean(wfe_values)), 4) if wfe_values else 0,
                "std": round(float(np.std(wfe_values)), 4) if wfe_values else 0
            }
        }
