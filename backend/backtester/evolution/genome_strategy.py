import numpy as np
import pandas as pd
from typing import List, Dict, Any

from backtester.strategies.base import BaseStrategy, Signal, StrategyConfig
from .gp_engine import GPEngine  # For primitives and compilation

class GenomeStrategy(BaseStrategy):
    """
    Adapter that allows an evolved GP expression tree to run as a standard Breakora strategy.
    This is used in the Walk-Forward engine and standard backtester to validate
    strategies that survived the evolutionary process.
    """
    
    def __init__(self, config: StrategyConfig):
        super().__init__(config)
        self.expression_str = config.params.get("expression")
        if not self.expression_str:
            raise ValueError("GenomeStrategy requires an 'expression' string parameter.")
            
        # We need a dummy engine just to get the compile environment
        # In a real scenario, we might want a lightweight compilation hook
        # but instantiating GPEngine without data just for compiling works.
        self.dummy_engine = GPEngine(pd.DataFrame({
            "close": [0], "returns": [0], "rsi": [0], "macd": [0],
            "macdsignal": [0], "atr": [0], "volatility": [0], "volume": [0]
        }), config={"pop_size": 1, "generations": 1})
        
        # Compile the string back into a runnable function
        # NOTE: deap.gp doesn't easily compile direct strings natively without eval or custom parsing.
        # But we can eval the string directly if we inject the primitives into locals.
        self.func = self._compile_from_string(self.expression_str, self.dummy_engine.pset)
        
    def _compile_from_string(self, expr_str: str, pset) -> callable:
        """Danger Zone: Evals the string. In production, sanitize this deeply."""
        # Setup context for eval
        context = {}
        for k, v in pset.primitives.items():
            for prim in v:
                context[prim.name] = prim.seq
        for terminal in pset.terminals.get(object, []):
            context[terminal.name] = terminal.value
            
        # Add our custom primitives mapped in gp_engine
        from .gp_engine import protected_div, where_cond, cross_over, protected_log, protected_sqrt
        context["add"] = np.add
        context["sub"] = np.subtract
        context["mul"] = np.multiply
        context["div"] = protected_div
        context["where"] = where_cond
        context["cross"] = cross_over
        
        # It's a lambda taking the 8 parameters
        code = f"lambda close, returns, rsi, macd, macdsignal, atr, vol, volume: {expr_str}"
        return eval(code, context)

    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Since the GP tree processes entirely across all bars at once efficiently,
        AND we only get data up to current bar, we must re-evaluate or use caching.
        For rigorous causal backtesting without lookahead bias, we process just the available df.
        """
        # Calculate standard indicator set used by the primitives
        import pandas_ta as ta
        
        indicators = df.copy()
        
        # We need at least sufficient bars to calculate these
        indicators['returns'] = indicators['close'].pct_change().fillna(0)
        
        # Safe calculations (try/except ensures we don't crash on very small dataframes early in walk-forward)
        try:
            indicators['rsi'] = ta.rsi(indicators['close'], length=14)
        except:
            indicators['rsi'] = 50.0
            
        try:
            macd = ta.macd(indicators['close'], fast=12, slow=26, sign=9)
            if macd is not None and len(macd.columns) >= 2:
                indicators['macd'] = macd.iloc[:, 0]
                indicators['macdsignal'] = macd.iloc[:, 2]
            else:
                indicators['macd'] = 0.0
                indicators['macdsignal'] = 0.0
        except:
            indicators['macd'] = 0.0
            indicators['macdsignal'] = 0.0
            
        try:
            indicators['atr'] = ta.atr(indicators['high'], indicators['low'], indicators['close'], length=14)
        except:
            indicators['atr'] = 0.0
            
        try:
            indicators['volatility'] = indicators['returns'].rolling(14).std()
        except:
            indicators['volatility'] = 0.0
            
        indicators.fillna(0, inplace=True)
        return indicators

    def generate_signal(self, indicators: pd.DataFrame, current_bar_index: int) -> Signal:
        """
        Evaluate the expression tree.
        Since our GP operates on numpy arrays, we evaluate it on the indicators dataframe.
        """
        # Ideally, we only evaluate the tree ONCE for the whole backtest and cache it
        # But `engine.py` calls this iteratively. We can evaluate it on `indicators` (which grows)
        # and just look at the last item.
        
        # Extract values
        c = indicators['close'].values
        r = indicators['returns'].values
        rsi = indicators['rsi'].values
        macd = indicators['macd'].values
        macdsig = indicators['macdsignal'].values
        atr = indicators['atr'].values
        vol = indicators['volatility'].values
        v = indicators['volume'].values
        
        # Evaluate 
        try:
            signal_arr = self.func(c, r, rsi, macd, macdsig, atr, vol, v)
            
            # If the tree crashed or returned a scalar, handle it
            if np.isscalar(signal_arr):
                signal_val = signal_arr
            else:
                signal_val = signal_arr[-1] # Gets the value for current_bar_index (which is the last row of indicators df)
                
            if signal_val > 0.5:
                return Signal.BUY
            elif signal_val < -0.5:
                return Signal.SELL
            return Signal.HOLD
            
        except Exception as e:
            # print(f"Error evaluating genome tree: {e}")
            return Signal.HOLD

    @classmethod
    def default_params(cls) -> dict:
        return {"expression": "add(rsi, macd)"}

    @classmethod
    def param_schema(cls) -> list[dict]:
        return [
            {"name": "expression", "type": "string", "default": "add(rsi, macd)", "description": "The GP string expression tree"}
        ]
