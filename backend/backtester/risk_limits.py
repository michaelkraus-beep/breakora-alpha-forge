"""
CVaR (Conditional Value at Risk) Circuit Breaker Module.

Implements tail-risk monitoring with hard circuit breaker logic.
When CVaR exceeds the configured threshold, all positions are force-liquidated
and new trading is suspended until volatility subsides.

Reference: SIB Blueprint Section I.9 — CVaR Circuit Breakers
"""

import numpy as np
import pandas as pd
from dataclasses import dataclass


@dataclass
class CircuitBreakerConfig:
    enabled: bool = True
    confidence: float = 0.99          # VaR confidence level
    max_cvar_pct: float = 0.15        # Max acceptable CVaR as fraction of equity
    check_interval_bars: int = 60     # Check every N bars (e.g., every hour on 1m)
    cooldown_bars: int = 120          # Bars to wait after trigger before resuming
    min_observations: int = 30        # Minimum equity points needed for CVaR calc


def compute_cvar(equity_values: list[float], confidence: float = 0.99) -> dict:
    """
    Compute Value-at-Risk and Conditional Value-at-Risk from equity curve.
    
    CVaR (Expected Shortfall) = mean of returns below the VaR threshold.
    This captures tail risk that VaR alone misses.
    
    Returns:
        dict with var, cvar, and diagnostic info
    """
    if len(equity_values) < 10:
        return {"var": 0.0, "cvar": 0.0, "n_observations": len(equity_values), "sufficient_data": False}
    
    returns = pd.Series(equity_values).pct_change().dropna()
    
    if len(returns) < 10 or returns.std() == 0:
        return {"var": 0.0, "cvar": 0.0, "n_observations": len(returns), "sufficient_data": False}
    
    # VaR: the (1 - confidence) quantile of returns (left tail)
    var_threshold = float(returns.quantile(1 - confidence))
    
    # CVaR: mean of all returns <= VaR (the expected loss in the tail)
    tail_returns = returns[returns <= var_threshold]
    
    if len(tail_returns) == 0:
        cvar = var_threshold
    else:
        cvar = float(tail_returns.mean())
    
    return {
        "var": var_threshold,
        "cvar": cvar,
        "n_observations": len(returns),
        "sufficient_data": True
    }


def check_circuit_breaker(
    equity_values: list[float],
    config: CircuitBreakerConfig
) -> dict:
    """
    Evaluate whether the circuit breaker should trigger.
    
    Returns:
        dict with:
            - triggered (bool): True if CVaR exceeds threshold
            - cvar (float): current CVaR value
            - threshold (float): the configured max
            - reason (str): human-readable explanation
    """
    if not config.enabled:
        return {"triggered": False, "reason": "Circuit breaker disabled"}
    
    if len(equity_values) < config.min_observations:
        return {"triggered": False, "reason": f"Insufficient data ({len(equity_values)}/{config.min_observations} points)"}
    
    result = compute_cvar(equity_values, config.confidence)
    
    if not result["sufficient_data"]:
        return {"triggered": False, "reason": "Insufficient return variance for CVaR calculation"}
    
    cvar_abs = abs(result["cvar"])
    triggered = cvar_abs > config.max_cvar_pct
    
    return {
        "triggered": triggered,
        "cvar": result["cvar"],
        "var": result["var"],
        "threshold": config.max_cvar_pct,
        "reason": f"CVaR={cvar_abs:.4f} {'>' if triggered else '<='} threshold={config.max_cvar_pct:.4f} at {config.confidence*100:.0f}% confidence"
    }
