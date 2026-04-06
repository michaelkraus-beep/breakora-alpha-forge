"""
Three-File Sandbox Architecture.

Provides Git-versioned, file-isolated strategy evaluation:
  - program.md: Locked optimization objective (immutable contract)
  - train.py: Mutable strategy code (written by GP engine)
  - prepare.py: Immutable evaluator (GT-Score + constraint checking)
  - loop.py: Orchestrator with Git commit/reset lifecycle
"""

from .loop import (
    init_workspace,
    write_strategy_to_sandbox,
    evaluate_from_sandbox,
    run_sandbox_loop,
    get_git_log,
    git_commit_if_improved,
    git_reset
)

from .prepare import (
    load_objective,
    evaluate_strategy
)
