"""
Signal Quality Index Module.

Implements Spearman Rank Information Coefficient (IC) with decay-line
monitoring. Measures the predictive power of strategy signals by computing
the rank correlation between predicted signal strength and actual forward
returns.

A decaying IC indicates the strategy is losing predictive power and
should trigger re-optimization or retirement.

Reference: SIB Blueprint Section I.11 — Signal Quality Index
"""

import numpy as np
from scipy.stats import spearmanr
from typing import Optional


def compute_rank_ic(
    signal_values: list[float],
    forward_returns: list[float]
) -> dict:
    """
    Compute Spearman Rank Information Coefficient between signal
    predictions and realized forward returns.
    
    IC > 0.05: meaningful predictive power
    IC > 0.10: strong alpha signal
    IC < 0.02: noise — no edge
    
    Args:
        signal_values: Strategy signal strength at time of prediction
        forward_returns: Actual returns realized after the signal
        
    Returns:
        Dict with ic, p_value, and quality classification
    """
    if len(signal_values) < 10 or len(forward_returns) < 10:
        return {
            "ic": 0.0, "p_value": 1.0, "quality": "insufficient_data",
            "n_observations": min(len(signal_values), len(forward_returns))
        }
    
    # Align lengths
    n = min(len(signal_values), len(forward_returns))
    signals = np.array(signal_values[:n])
    returns = np.array(forward_returns[:n])
    
    # Remove NaN/Inf
    valid = np.isfinite(signals) & np.isfinite(returns)
    signals = signals[valid]
    returns = returns[valid]
    
    if len(signals) < 10:
        return {
            "ic": 0.0, "p_value": 1.0, "quality": "insufficient_data",
            "n_observations": len(signals)
        }
    
    ic, p_value = spearmanr(signals, returns)
    
    # Classify quality
    abs_ic = abs(ic)
    if abs_ic >= 0.10:
        quality = "strong"
        color = "#00FF88"
    elif abs_ic >= 0.05:
        quality = "meaningful"
        color = "#4ECDC4"
    elif abs_ic >= 0.02:
        quality = "weak"
        color = "#F5A623"
    else:
        quality = "noise"
        color = "#FF4B5C"
    
    return {
        "ic": round(float(ic), 6),
        "p_value": round(float(p_value), 6),
        "quality": quality,
        "color": color,
        "n_observations": len(signals)
    }


def rolling_ic(
    signal_values: list[float],
    forward_returns: list[float],
    window: int = 50,
    step: int = 10
) -> list[dict]:
    """
    Compute rolling IC over sliding windows to detect signal decay.
    
    A declining IC trendline indicates the strategy's alpha is
    degrading and parameters may need re-optimization.
    
    Args:
        signal_values: Full series of signal strengths
        forward_returns: Full series of realized forward returns
        window: Rolling window size
        step: Step size between windows
        
    Returns:
        List of dicts: [{window_start, window_end, ic, p_value}, ...]
    """
    n = min(len(signal_values), len(forward_returns))
    if n < window:
        return []
    
    signals = np.array(signal_values[:n])
    returns = np.array(forward_returns[:n])
    
    results = []
    for start in range(0, n - window + 1, step):
        end = start + window
        seg_sig = signals[start:end]
        seg_ret = returns[start:end]
        
        valid = np.isfinite(seg_sig) & np.isfinite(seg_ret)
        seg_sig = seg_sig[valid]
        seg_ret = seg_ret[valid]
        
        if len(seg_sig) < 10:
            continue
        
        ic, pval = spearmanr(seg_sig, seg_ret)
        
        results.append({
            "window_start": start,
            "window_end": end,
            "ic": round(float(ic), 6),
            "p_value": round(float(pval), 6)
        })
    
    return results


def ic_decay_diagnostic(rolling_ic_values: list[dict]) -> dict:
    """
    Diagnose whether the IC is decaying over time.
    
    Fits a simple linear regression to the IC timeseries and checks
    the slope:
      - Positive slope: signal strengthening
      - Near-zero slope: stable signal
      - Negative slope: signal decaying (needs re-optimization)
    
    Args:
        rolling_ic_values: Output from rolling_ic()
        
    Returns:
        Dict with slope, trend classification, and recommendation
    """
    if len(rolling_ic_values) < 3:
        return {
            "trend": "insufficient_data",
            "slope": 0.0,
            "recommendation": "Need more data for decay analysis"
        }
    
    ic_series = np.array([r["ic"] for r in rolling_ic_values])
    x = np.arange(len(ic_series))
    
    # Simple linear regression: slope
    n = len(x)
    slope = (n * np.sum(x * ic_series) - np.sum(x) * np.sum(ic_series)) / \
            (n * np.sum(x**2) - np.sum(x)**2)
    
    slope = float(slope)
    
    if slope > 0.001:
        trend = "strengthening"
        color = "#00FF88"
        recommendation = "Signal quality improving. Current parameters performing well."
    elif slope > -0.001:
        trend = "stable"
        color = "#4ECDC4"
        recommendation = "Signal quality stable. No action needed."
    elif slope > -0.005:
        trend = "mild_decay"
        color = "#F5A623"
        recommendation = "Early signal decay detected. Consider scheduling re-optimization."
    else:
        trend = "severe_decay"
        color = "#FF4B5C"
        recommendation = "Severe signal decay. Immediate re-optimization or strategy retirement required."
    
    return {
        "trend": trend,
        "slope": round(slope, 6),
        "color": color,
        "recommendation": recommendation,
        "mean_ic": round(float(np.mean(ic_series)), 6),
        "latest_ic": round(float(ic_series[-1]), 6),
        "ic_std": round(float(np.std(ic_series)), 6)
    }


def compute_signal_quality_from_trades(trades: list[dict]) -> dict:
    """
    Convenience function: extract signal quality from completed trades.
    
    Uses trade size as signal strength proxy and pnl_pct as forward return.
    This provides a practical IC measurement for strategies that don't
    emit explicit signal strengths.
    
    Args:
        trades: List of completed trade dicts with 'size' and 'pnl_pct'
        
    Returns:
        Full signal quality report
    """
    if len(trades) < 10:
        return {
            "overall_ic": {"ic": 0.0, "quality": "insufficient_data"},
            "rolling_ic": [],
            "decay_diagnostic": {"trend": "insufficient_data"}
        }
    
    # Use position size as signal strength proxy
    # Larger positions imply higher conviction
    signal_values = [t.get('size', 1.0) for t in trades]
    forward_returns = [t.get('pnl_pct', 0.0) for t in trades]
    
    overall = compute_rank_ic(signal_values, forward_returns)
    rolling = rolling_ic(signal_values, forward_returns, window=max(10, len(trades) // 5))
    decay = ic_decay_diagnostic(rolling)
    
    return {
        "overall_ic": overall,
        "rolling_ic": rolling,
        "decay_diagnostic": decay
    }
