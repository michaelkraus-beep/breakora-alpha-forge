"""
Three-File Sandbox: prepare.py (Immutable Evaluator)

This file is READ-ONLY at runtime. It contains the scoring pipeline
that evaluates whatever strategy code exists in `train.py`.

The GP engine MUST NOT modify this file. It loads the objective from
`program.md` and scores the strategy expression from `train.py`
against immutable evaluation criteria.

Functions extracted from fitness.py — GT-Score and DSR gating.
"""

import math
import json
import numpy as np
import yaml
from pathlib import Path


def load_objective(program_path: str = None) -> dict:
    """Load the locked optimization objective from program.md."""
    if program_path is None:
        program_path = str(Path(__file__).parent / "program.md")
    
    with open(program_path, "r", encoding="utf-8") as f:
        content = f.read()
    
    # Parse YAML content (the file is YAML with markdown extension)
    return yaml.safe_load(content)


def evaluate_strategy(
    signal_array: np.ndarray,
    data: dict,
    objective: dict,
    tree_depth: int = 0
) -> dict:
    """
    Immutable evaluation pipeline.
    
    Takes the signal array from train.py's strategy_expression(),
    applies realistic execution physics, computes GT-Score, and
    checks all constraints from program.md.
    
    Args:
        signal_array: Strategy signal output (>0.1=long, <-0.1=short)
        data: Dict with 'returns', 'close' arrays and execution params
        objective: Parsed program.md objective
        tree_depth: GP tree depth for parsimony pressure
        
    Returns:
        Dict with score, metrics, constraint_violations, passed
    """
    returns = data['returns']
    taker_fee = data.get('taker_fee', 0.001)
    slippage_bps = data.get('slippage_bps', 1.0)
    is_oos_ratio = data.get('is_oos_ratio', 0.7)
    
    # Map signals to positions
    positions = np.zeros_like(signal_array, dtype=int)
    positions = np.where(signal_array > 0.1, 1, positions)
    positions = np.where(signal_array < -0.1, -1, positions)
    
    # Execution costs
    trades = np.abs(np.diff(positions))
    cost_rate = taker_fee + (slippage_bps / 10000.0)
    costs = trades * cost_rate
    
    # Strategy returns (shifted for lookahead prevention)
    strat_returns = (positions[:-1] * returns[1:]) - costs
    
    # IS/OOS split
    split_idx = int(len(strat_returns) * is_oos_ratio)
    is_returns = strat_returns[:split_idx]
    oos_returns = strat_returns[split_idx:]
    
    # Equity curves
    is_equity = np.cumprod(1 + is_returns) * 10000
    oos_equity = np.cumprod(1 + oos_returns) * 10000
    
    # Check minimum trades constraint
    constraints = objective.get('constraints', {})
    n_trades = int(np.sum(np.abs(np.diff(positions)) > 0))
    min_trades = constraints.get('min_trades', 20)
    
    violations = []
    
    if n_trades < min_trades:
        violations.append(f"trades={n_trades} < min={min_trades}")
    
    # Max drawdown check
    if len(is_equity) > 0:
        peak = np.maximum.accumulate(is_equity)
        drawdown = (peak - is_equity) / peak
        max_dd = float(np.max(drawdown)) if len(drawdown) > 0 else 0.0
        max_dd_limit = constraints.get('max_drawdown', 0.30)
        if max_dd > max_dd_limit:
            violations.append(f"max_dd={max_dd:.2%} > limit={max_dd_limit:.2%}")
    else:
        max_dd = 0.0
    
    # Win rate check
    trade_pnls = []
    pos_changes = np.diff(positions)
    in_position = False
    entry_idx = 0
    for idx in range(len(pos_changes)):
        if not in_position and pos_changes[idx] != 0:
            in_position = True
            entry_idx = idx
        elif in_position and pos_changes[idx] != 0:
            pnl = float(np.sum(is_returns[entry_idx:idx+1])) if idx+1 <= len(is_returns) else 0.0
            trade_pnls.append(pnl)
            # Check if re-entering
            if pos_changes[idx] != 0:
                entry_idx = idx
            else:
                in_position = False
    
    win_rate = len([p for p in trade_pnls if p > 0]) / max(len(trade_pnls), 1)
    min_wr = constraints.get('min_win_rate', 0.35)
    if len(trade_pnls) >= min_trades and win_rate < min_wr:
        violations.append(f"win_rate={win_rate:.2%} < min={min_wr:.2%}")
    
    # GT-Score calculation (immutable copy from fitness.py)
    gt = _compute_gt_score(is_returns, is_equity, tree_depth, 
                           constraints.get('max_tree_depth', 8))
    
    # Sharpe ratio
    sharpe = 0.0
    if len(is_returns) > 1 and np.std(is_returns) > 0:
        sharpe = float(np.mean(is_returns) / np.std(is_returns) * np.sqrt(252))
    
    passed = len(violations) == 0 and gt > 0
    
    return {
        "score": float(gt) if passed else 0.0,
        "gt_score": float(gt),
        "sharpe": sharpe,
        "max_drawdown": max_dd,
        "win_rate": win_rate,
        "n_trades": n_trades,
        "violations": violations,
        "passed": passed,
        "is_equity_final": float(is_equity[-1]) if len(is_equity) > 0 else 10000.0,
        "oos_equity_final": float(oos_equity[-1]) if len(oos_equity) > 0 else 10000.0
    }


def _compute_gt_score(returns, equity_curve, tree_depth=0, max_depth=8):
    """
    GT-Score: μ * ln(z) * R² / σ_d
    Immutable copy — never modify this function.
    """
    if len(returns) < 10:
        return 0.0
    
    mu = float(np.mean(returns))
    if mu <= 0:
        return 0.0
    
    z = len(returns)
    
    # R² from linear regression on equity curve
    x = np.arange(len(equity_curve))
    if len(equity_curve) < 2:
        return 0.0
    
    # Simple R²
    corr_matrix = np.corrcoef(x, equity_curve)
    r_squared = corr_matrix[0, 1] ** 2 if not np.isnan(corr_matrix[0, 1]) else 0.0
    
    # Downside deviation
    downside = returns[returns < 0]
    sigma_d = float(np.std(downside)) if len(downside) > 0 else float(np.std(returns))
    
    if sigma_d == 0:
        return 0.0
    
    gt = (mu * math.log(z) * r_squared) / sigma_d
    
    # Parsimony pressure
    if tree_depth > 0 and max_depth > 0:
        complexity_penalty = 1.0 - (tree_depth / (max_depth * 2))
        gt *= max(0.1, complexity_penalty)
    
    return gt
