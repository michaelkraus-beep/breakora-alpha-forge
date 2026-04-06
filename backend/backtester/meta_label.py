"""
Meta-Labeling: Secondary Probability Layer.

Implements the Marcos López de Prado meta-labeling paradigm:
  - Primary model: existing strategy signal (BUY/SELL direction)
  - Secondary model: logistic classifier predicting P(signal succeeds)
  - Position scaling: size = base_size * sigmoid(meta_probability)

The meta-model trains on historical signal outcomes using market
microstructure features (recent volatility, ATR regime, win streak,
volume profile). It activates only after a configurable warm-up period.

Reference: SIB Blueprint Section I.6 — Meta-Labeling
"""

import math
import numpy as np
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MetaLabelConfig:
    enabled: bool = False
    warmup_trades: int = 30        # Min trades before meta-label activates
    feature_lookback: int = 20     # Bars of features for classification
    min_confidence: float = 0.3    # Below this → skip the trade entirely
    scale_mode: str = "sigmoid"    # "sigmoid" or "linear"


@dataclass
class MetaLabelState:
    """Tracks meta-labeling state across the backtest."""
    signal_log: list = field(default_factory=list)    # [{features, outcome}, ...]
    weights: Optional[np.ndarray] = None
    bias: float = 0.0
    is_trained: bool = False
    n_features: int = 6


def _extract_features(
    equity_curve: list[dict],
    trades: list[dict],
    bar: dict,
    indicators,
    bar_index: int,
    lookback: int = 20
) -> np.ndarray:
    """
    Extract market microstructure features for the meta-classifier.
    
    Features (6 total):
      0. Rolling volatility (ATR / close)
      1. ATR quantile (current ATR vs recent ATR range) 
      2. Recent win rate (last N trades)
      3. Drawdown depth (current drawdown %)
      4. Volume ratio (current / rolling avg)
      5. Trend strength (close vs SMA proxy)
    """
    features = np.zeros(6)
    
    close = bar.get('close', 0)
    atr = bar.get('atr', 0)
    volume = bar.get('quote_volume', bar.get('volume', 0))
    
    if close <= 0:
        return features
    
    # 0. Rolling volatility
    features[0] = atr / close if close > 0 else 0
    
    # 1. ATR quantile (normalize to 0-1)
    if bar_index >= lookback and hasattr(indicators, 'iloc'):
        recent_atr = indicators['atr'].iloc[max(0, bar_index - lookback):bar_index]
        if len(recent_atr) > 0 and recent_atr.max() > recent_atr.min():
            features[1] = (atr - recent_atr.min()) / (recent_atr.max() - recent_atr.min())
    
    # 2. Recent win rate
    if trades:
        recent = trades[-min(len(trades), lookback):]
        wins = sum(1 for t in recent if t.get('pnl', 0) > 0)
        features[2] = wins / len(recent)
    
    # 3. Drawdown depth
    if equity_curve:
        current_eq = equity_curve[-1].get('equity', 0)
        peak = max(e.get('equity', 0) for e in equity_curve)
        if peak > 0:
            features[3] = (peak - current_eq) / peak
    
    # 4. Volume ratio
    if bar_index >= lookback and hasattr(indicators, 'iloc'):
        vol_col = 'quote_volume' if 'quote_volume' in indicators.columns else 'volume'
        if vol_col in indicators.columns:
            recent_vol = indicators[vol_col].iloc[max(0, bar_index - lookback):bar_index].mean()
            if recent_vol > 0:
                features[4] = volume / recent_vol
    
    # 5. Trend strength (close vs simple moving avg)
    if bar_index >= lookback and hasattr(indicators, 'iloc'):
        sma = indicators['close'].iloc[max(0, bar_index - lookback):bar_index].mean()
        if sma > 0:
            features[5] = (close - sma) / sma
    
    return features


def _sigmoid(x: float) -> float:
    """Numerically stable sigmoid."""
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    else:
        ez = math.exp(x)
        return ez / (1.0 + ez)


def _train_logistic(signal_log: list, n_features: int = 6) -> tuple:
    """
    Train a simple logistic regression on accumulated signal outcomes.
    Uses online gradient descent — fast, no external ML dependency.
    
    Args:
        signal_log: List of {features: np.ndarray, outcome: 0 or 1}
        n_features: Number of features
        
    Returns:
        (weights, bias) tuple
    """
    if len(signal_log) < 10:
        return np.zeros(n_features), 0.0
    
    # Mini-batch gradient descent
    lr = 0.01
    weights = np.zeros(n_features)
    bias = 0.0
    
    # Shuffle and train for a few epochs
    indices = list(range(len(signal_log)))
    
    for epoch in range(5):
        np.random.shuffle(indices)
        for idx in indices:
            entry = signal_log[idx]
            x = entry['features']
            y = entry['outcome']
            
            # Forward pass
            z = float(np.dot(weights, x)) + bias
            pred = _sigmoid(z)
            
            # Gradient
            error = pred - y
            weights -= lr * error * x
            bias -= lr * error
    
    return weights, bias


def predict_meta_probability(
    state: MetaLabelState,
    features: np.ndarray
) -> float:
    """
    Predict the probability that the current signal will succeed.
    
    Args:
        state: Current meta-label state with trained weights
        features: Feature vector for current bar
        
    Returns:
        Probability [0, 1] that the signal will succeed
    """
    if not state.is_trained or state.weights is None:
        return 0.5  # Neutral when untrained
    
    z = float(np.dot(state.weights, features)) + state.bias
    return _sigmoid(z)


def scale_position_size(
    base_size_usd: float,
    meta_probability: float,
    config: MetaLabelConfig
) -> float:
    """
    Scale position size based on meta-label confidence.
    
    Args:
        base_size_usd: Original position size from Kelly/flat sizing
        meta_probability: P(signal success) from meta-model
        config: Meta-label configuration
        
    Returns:
        Adjusted position size (0 if below min_confidence)
    """
    if meta_probability < config.min_confidence:
        return 0.0  # Skip this trade entirely
    
    if config.scale_mode == "sigmoid":
        # Center sigmoid around 0.5 and scale: 
        # P=0.5 → scale=0.5, P=0.8 → scale~0.73, P=1.0 → scale=1.0
        scale = _sigmoid((meta_probability - 0.5) * 4)
    else:
        # Linear scaling: P directly maps to fraction
        scale = meta_probability
    
    return base_size_usd * scale


def record_signal_outcome(
    state: MetaLabelState,
    features: np.ndarray,
    trade_pnl: float,
    config: MetaLabelConfig
):
    """
    Record a completed trade's outcome for meta-model training.
    
    Call this when a trade closes. The meta-model learns whether
    features at signal time predicted a winning or losing trade.
    
    Args:
        state: Meta-label state to update
        features: Feature vector at signal time
        trade_pnl: Realized PnL of the trade
        config: Meta-label configuration
    """
    outcome = 1 if trade_pnl > 0 else 0
    
    state.signal_log.append({
        'features': features.copy(),
        'outcome': outcome
    })
    
    # Re-train when we have enough data
    if len(state.signal_log) >= config.warmup_trades:
        state.weights, state.bias = _train_logistic(
            state.signal_log, state.n_features
        )
        state.is_trained = True
