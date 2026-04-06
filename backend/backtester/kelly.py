"""
Fractional-Kelly Position Sizing Module.

Implements the Kelly Criterion for optimal bet sizing, scaled by a safety
fraction to reduce variance. Position sizes dynamically adjust based on
the strategy's running win rate and payoff ratio.

Reference: SIB Blueprint Section I.7 — Fractional-Kelly Scaling
"""

import numpy as np
from typing import Optional


def kelly_fraction(
    win_rate: float,
    avg_win: float,
    avg_loss: float,
    fraction: float = 0.5
) -> float:
    """
    Compute the Fractional Kelly bet fraction.
    
    Full Kelly: f* = (W*B - L) / B
    Where:
        W = win rate
        L = loss rate = 1 - W
        B = win/loss ratio (avg_win / avg_loss)
    
    We then multiply by `fraction` (typically 0.25-0.5) to reduce variance
    at the cost of slower growth — the standard institutional practice.
    
    Args:
        win_rate: Fraction of winning trades (0-1)
        avg_win: Average profit on winning trades (absolute $)
        avg_loss: Average loss on losing trades (absolute $, positive number)
        fraction: Safety fraction (0.5 = Half-Kelly, standard conservative)
        
    Returns:
        Recommended position size as fraction of equity (0.0 to ~0.25)
    """
    if avg_loss <= 0 or win_rate <= 0 or win_rate >= 1:
        return 0.0
    
    b = avg_win / avg_loss  # Payoff ratio
    loss_rate = 1 - win_rate
    
    # Kelly formula: f* = (W*B - L) / B
    full_kelly = (win_rate * b - loss_rate) / b
    
    # Clamp: negative Kelly means no edge — don't bet
    if full_kelly <= 0:
        return 0.0
    
    # Apply safety fraction and cap at reasonable maximum
    scaled = full_kelly * fraction
    return min(scaled, 0.25)  # Never risk more than 25% of equity per trade


def rolling_kelly(
    trades: list[dict],
    lookback: int = 30,
    fraction: float = 0.5,
    min_trades: int = 10
) -> float:
    """
    Compute Kelly fraction from the most recent N trades.
    
    This provides a Dynamic Kelly that adapts to the strategy's
    recent performance rather than using lifetime statistics.
    
    Args:
        trades: List of completed trade dicts with 'pnl' key
        lookback: Number of recent trades to consider
        fraction: Kelly safety fraction
        min_trades: Minimum trades needed before Kelly activates
        
    Returns:
        Recommended position size fraction (0.0 if insufficient data)
    """
    if len(trades) < min_trades:
        return 0.0
    
    recent = trades[-lookback:]
    pnls = [t['pnl'] for t in recent]
    
    winners = [p for p in pnls if p > 0]
    losers = [abs(p) for p in pnls if p <= 0]
    
    if not winners or not losers:
        return 0.0
    
    win_rate = len(winners) / len(recent)
    avg_win = np.mean(winners)
    avg_loss = np.mean(losers)
    
    return kelly_fraction(win_rate, avg_win, avg_loss, fraction)


def kelly_degradation_curve(
    trades: list[dict],
    fractions: Optional[list[float]] = None,
    initial_capital: float = 10000.0
) -> list[dict]:
    """
    Simulate equity curves at varying Kelly fractions to show the
    Leverage Stress-Tester visualization.
    
    Returns data for a chart plotting Kelly fraction vs final equity
    and max drawdown — revealing the "safe zone" before over-leverage
    destroys returns.
    
    Args:
        trades: List of completed trade dicts with 'pnl_pct' key
        fractions: Kelly fractions to test (default: 0.05 to 1.0)
        initial_capital: Starting equity
        
    Returns:
        List of dicts: [{fraction, final_equity, max_drawdown, cagr}, ...]
    """
    if not trades:
        return []
    
    if fractions is None:
        fractions = [round(f * 0.05, 2) for f in range(1, 21)]  # 0.05 to 1.00
    
    pnl_pcts = [t.get('pnl_pct', 0) for t in trades]
    results = []
    
    for frac in fractions:
        equity = initial_capital
        peak = initial_capital
        max_dd = 0
        
        for pnl_pct in pnl_pcts:
            # Scale the trade's return by the Kelly fraction
            trade_return = pnl_pct * (frac / 0.1)  # Normalize relative to default 10%
            equity *= (1 + trade_return)
            equity = max(equity, 0.01)  # Floor to prevent negative
            
            if equity > peak:
                peak = equity
            dd = (peak - equity) / peak if peak > 0 else 0
            if dd > max_dd:
                max_dd = dd
        
        results.append({
            "fraction": frac,
            "final_equity": round(equity, 2),
            "total_return": round((equity - initial_capital) / initial_capital, 4),
            "max_drawdown": round(max_dd, 4)
        })
    
    return results
