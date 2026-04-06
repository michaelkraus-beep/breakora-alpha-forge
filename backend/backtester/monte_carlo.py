"""
Monte Carlo Sequence Risk Module.

Implements trade reshuffling and bootstrap resampling to construct
Volatility Probability Cones. Eliminates sequence risk by proving
that a strategy's edge is not dependent on the specific chronological
order of trades.

Reference: SIB Blueprint Section I.5 — Monte Carlo Robustness
"""

import numpy as np
from typing import Optional


def reshuffle_trades(
    trade_pnls: list[float],
    initial_capital: float = 10000.0,
    n_iterations: int = 1000,
    seed: Optional[int] = 42
) -> list[list[float]]:
    """
    Chronological reshuffling: randomly permute trade PnLs and
    reconstruct equity curves to test if outcome is sequence-dependent.
    
    Args:
        trade_pnls: List of individual trade PnL values (absolute $)
        initial_capital: Starting equity
        n_iterations: Number of Monte Carlo permutations
        seed: Random seed for reproducibility
        
    Returns:
        List of equity curves (each is a list of equity values)
    """
    if not trade_pnls or len(trade_pnls) < 2:
        return []
    
    rng = np.random.default_rng(seed)
    pnls = np.array(trade_pnls)
    simulations = []
    
    for _ in range(n_iterations):
        shuffled = rng.permutation(pnls)
        equity = initial_capital + np.cumsum(shuffled)
        simulations.append(equity.tolist())
    
    return simulations


def bootstrap_resample(
    trade_pnls: list[float],
    initial_capital: float = 10000.0,
    n_iterations: int = 1000,
    seed: Optional[int] = 42
) -> list[list[float]]:
    """
    Bootstrap resampling: sample trades WITH replacement to stress-test
    edge robustness under different sampling conditions.
    
    This tests whether the strategy has enough winners to survive
    even when unlucky streaks are overrepresented.
    
    Args:
        trade_pnls: List of individual trade PnL values (absolute $)
        initial_capital: Starting equity
        n_iterations: Number of bootstrap samples
        seed: Random seed for reproducibility
        
    Returns:
        List of equity curves (each is a list of equity values)
    """
    if not trade_pnls or len(trade_pnls) < 2:
        return []
    
    rng = np.random.default_rng(seed)
    pnls = np.array(trade_pnls)
    simulations = []
    
    for _ in range(n_iterations):
        resampled = rng.choice(pnls, size=len(pnls), replace=True)
        equity = initial_capital + np.cumsum(resampled)
        simulations.append(equity.tolist())
    
    return simulations


def probability_cone(
    simulations: list[list[float]],
    percentiles: list[int] = [5, 25, 50, 75, 95]
) -> dict:
    """
    Build confidence bands from simulation matrix.
    
    Returns a dict mapping each percentile to a list of equity values,
    forming a "Volatility Probability Cone" visualization.
    
    Args:
        simulations: List of equity curves from reshuffle or bootstrap
        percentiles: Which percentile bands to compute
        
    Returns:
        {"p5": [...], "p25": [...], "p50": [...], "p75": [...], "p95": [...]}
    """
    if not simulations:
        return {}
    
    # Pad shorter simulations to max length
    max_len = max(len(s) for s in simulations)
    padded = []
    for s in simulations:
        if len(s) < max_len:
            # Extend with last value
            s = s + [s[-1]] * (max_len - len(s))
        padded.append(s)
    
    arr = np.array(padded)
    
    return {
        f"p{p}": np.percentile(arr, p, axis=0).tolist()
        for p in percentiles
    }


def monte_carlo_summary(
    simulations: list[list[float]],
    initial_capital: float = 10000.0
) -> dict:
    """
    Compute summary statistics from Monte Carlo simulations.
    
    Returns:
        Dict with ruin probability, median final equity,
        confidence interval, and sequence risk score.
    """
    if not simulations:
        return {}
    
    final_equities = np.array([s[-1] for s in simulations])
    max_drawdowns = []
    
    for sim in simulations:
        eq = np.array(sim)
        peak = np.maximum.accumulate(eq)
        dd = (peak - eq) / np.where(peak > 0, peak, 1)
        max_drawdowns.append(float(dd.max()))
    
    max_drawdowns = np.array(max_drawdowns)
    
    # Ruin probability: % of simulations ending below initial capital
    ruin_prob = float(np.mean(final_equities < initial_capital))
    
    # Sequence risk score: std of final equities / mean of final equities
    # Higher = more sequence-dependent = worse
    seq_risk = float(np.std(final_equities) / np.mean(final_equities)) if np.mean(final_equities) > 0 else 0
    
    return {
        "n_simulations": len(simulations),
        "ruin_probability": round(ruin_prob, 4),
        "median_final_equity": round(float(np.median(final_equities)), 2),
        "mean_final_equity": round(float(np.mean(final_equities)), 2),
        "p5_final_equity": round(float(np.percentile(final_equities, 5)), 2),
        "p95_final_equity": round(float(np.percentile(final_equities, 95)), 2),
        "median_max_drawdown": round(float(np.median(max_drawdowns)), 4),
        "p95_max_drawdown": round(float(np.percentile(max_drawdowns, 95)), 4),
        "sequence_risk_score": round(seq_risk, 4),
        "sequence_risk_label": "Low" if seq_risk < 0.1 else "Medium" if seq_risk < 0.25 else "High"
    }
