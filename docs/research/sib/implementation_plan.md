# Implementation Plan: Self-Improving Backtester (SIB)

## Phase 1: Research & Discovery (COMPLETED)
- [x] **50-Iteration Research Loop**: Complete spec in `research_log.md`.
- [x] **Metric Definition**: GT-Score, DSR, and MDL complexity coefficients locked.
- [x] **Architecture Design**: Three-File protocol defined (program, train, prepare).

## Phase 2: Implementation (IN PROGRESS)

### Milestone 1: The Three-File Prototype
Create the `/experiments/sib_prototype/` directory to house the initial sandbox:
1. **`program.md`**: The system's "Self-Updating" mission control.
2. **`train.py`**: A template for strategy generation (NumPy/Pandas logic).
3. **`prepare.py`**: The IMMUTABLE evaluation engine (Golden Rule).

### Milestone 2: Sandbox & Git Control
Implement local shell scripts for "Commit or Reset" logic:
- `sib_run.ps1`: Orchestrates the 50-iteration loop.
- `git_check.py`: Verifies alpha thresholds before committing to `sib-elite` branch.
- `reset_sandbox.py`: Cleans the workspace on failure or "Red-Team" rejection.

### Milestone 3: Feature & Factor Store
Initialize the vectorized data access layer:
- **Matrix Store (HDF5)**: Pre-calculated features including RSIs, Momentum, and FracDiff.
- **Symbol Embeddings**: Character vectors for all tickers (BTC, ETH, Altcoins).

---

## User Review Required

> [!IMPORTANT]
> **Data Location**: All SIB artifacts and project files are now strictly maintained on **Drive F:** in accordance with project rules.

> [!CAUTION]
> **Safety**: The `prepare.py` file must remain immutable within the sandbox to prevent the AI from "Self-Hacking" its own fitness scores.

---

## Open Questions
1. Should the initial prototype focus exclusively on **BTC-PERP** or a broader **Altcoin Cluster** (e.g., SOL/AVAX/LINK)?
2. Do you have a preferred local LLM for the Research Agent (e.g., Llama 3 8B, Qwen 2.5 7B), or should we use the default Antigravity endpoint?

---

## Verification Plan
### Automated Tests
- `pytest tests/sib/`: Verify GT-Score calculation against a static "Baseline" strategy with known results.
- `test_sandbox.ps1`: Force a "Bad Strategy" and confirm it is correctly discarded via `git reset --hard`.

### Manual Verification
- Review the `docs/research/sib/research_log.md` for any remaining technical gaps.
