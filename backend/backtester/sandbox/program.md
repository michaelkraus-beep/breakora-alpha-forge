# Three-File Sandbox: program.md
# This file defines the LOCKED optimization objective.
# Read-only at runtime — changes require process restart.
# ─────────────────────────────────────────────────────

objective:
  primary_metric: gt_score          # GT-Score is the SIB's primary fitness
  secondary_metric: sharpe_ratio    # Sharpe for tie-breaking
  direction: maximize
  
constraints:
  min_trades: 20                    # Reject strategies with < 20 trades
  max_drawdown: 0.30                # Reject if max DD > 30%
  min_win_rate: 0.35                # Reject if win rate < 35%
  dsr_required: true                # Must pass Deflated Sharpe Ratio gate
  max_tree_depth: 8                 # GP tree complexity limit
  
execution_budget:
  max_seconds_per_eval: 300         # 5-minute timeout per candidate
  max_generations: 50               # Hard cap on GP generations
  
asset_class: crypto
default_symbol: btcusdt
default_timeframe: 15m

notes: |
  This file is the immutable contract between the GP engine and the
  evaluation pipeline. The optimizer may freely mutate `train.py`,
  but it MUST NOT alter this file or `prepare.py`.
  
  Any strategy that violates these constraints is assigned fitness = 0.
