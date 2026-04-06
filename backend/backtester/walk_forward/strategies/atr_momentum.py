import pandas as pd
import numpy as np
from scipy.signal import lfilter
import optuna

from .base import BaseWFStrategy, Signal, WFStrategyConfig

class ATRMomentumStrategy(BaseWFStrategy):
    """
    ATR-scaled momentum strategy for walk-forward testing.
    Uses strict causal smoothing via scipy.signal.lfilter.
    """

    @classmethod
    def define_params(cls, trial: optuna.Trial) -> dict:
        return {
            "atr_period": trial.suggest_int("atr_period", 5, 20),
            "mom_period": trial.suggest_int("mom_period", 5, 50),
            "smooth_period": trial.suggest_int("smooth_period", 2, 20),
            "threshold": trial.suggest_float("threshold", 0.5, 3.0),
        }

    def calculate_indicators(self, historical_data: pd.DataFrame) -> pd.DataFrame:
        df = historical_data.copy()
        p = self.config.params

        # 1. ATR (Native implementation to bypass pandas-ta version issues)
        high_low = df['high'] - df['low']
        high_close = np.abs(df['high'] - df['close'].shift(1))
        low_close = np.abs(df['low'] - df['close'].shift(1))
        
        true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
        
        # Wilder's Smoothing approximation via EMA
        alpha = 1.0 / p['atr_period']
        df['atr'] = true_range.ewm(alpha=alpha, adjust=False).mean()

        # 2. Raw Momentum (Close difference over mom_period). causal since it looks backward.
        df['mom_raw'] = df['close'].diff(p['mom_period'])

        # 3. ATR-Scaled Momentum
        df['mom_scaled'] = df['mom_raw'] / (df['atr'] + 1e-9)

        # 4. Strictly Causal Smoothing using lfilter (Exponential Moving Average approximation)
        alpha = 2.0 / (p['smooth_period'] + 1.0)
        b = [alpha]
        a = [1.0, -(1.0 - alpha)]

        # Fill NaNs with 0 temporarily for filter, then restore
        scaled_filled = df['mom_scaled'].fillna(0)
        
        # lfilter applies difference equation forward: y[n] = b[0]x[n] - a[1]y[n-1]
        # This is 100% causal and safe for pre-calculation over the whole df.
        smoothed = lfilter(b, a, scaled_filled.values)
        
        df['mom_smoothed'] = smoothed
        
        # Restore NaNs
        df.loc[df['mom_scaled'].isna(), 'mom_smoothed'] = np.nan

        return df

    def generate_signal(self, indicators: pd.DataFrame, current_bar_index: int) -> Signal:
        if current_bar_index < 0 or current_bar_index >= len(indicators):
            return Signal.HOLD
            
        row = indicators.iloc[current_bar_index]
        
        if pd.isna(row['mom_smoothed']):
            return Signal.HOLD
            
        val = row['mom_smoothed']
        threshold = self.config.params['threshold']
        
        if val > threshold:
            return Signal.BUY
        elif val < -threshold:
            return Signal.SELL
            
        return Signal.HOLD
