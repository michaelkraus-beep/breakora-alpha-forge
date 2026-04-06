# Breakora User Manual: Complete Component Guide

Welcome to the Breakora Trading Station. The platform follows the **Beehive Design System** — a unified hexagonal aesthetic with clip-path shapes, honeycomb SVG backgrounds, and a cyan/purple glow palette on a dark zinc-950 base.

---

## DASHBOARD: Live Workspace
The dashboard is powered by a dynamic window-management system (`flexlayout-react`) allowing you to freely drag, drop, minimize, and tab any of the components listed below.

### 1. Advanced Candlestick & Footprint Chart
**Description:** The core charting engine blending traditional OHLC data with deep volumetric footprint data.
- **Footprint Mode:** Toggle between `Overlay` and `Side-by-Side` to visualize buy/sell delta at every price level.
- **ML Integration:** Automated Support/Resistance detection and ML-driven zone identification.
- **Volume Profile:** Real-time horizontal volume data (VPVR) with configurable resolution bins.

### 2. Tape & Order Flow (FootTape / NuTape)
**Description:** High-speed visualizations of real-time executed trades.
- **NuTape Logic:** Automatically groups rapid successive orders from the same market actor to reveal true institutional execution size.
- **Aggression Grading:** Distinguishes aggressive market buying (green) from selling (red) using intensity grading.

### 3. Order Book View (DOM)
**Description:** Depth of Market (DOM) rendering the limit order book context.
- **Liquidity Walls:** Highlights large resting limit orders above and below the current price. 

### 4. Adaptive Phase Squeezer
**Description:** An ML-augmented oscillator designed to detect explosive momentum phases (squeezes) before they resolve.
- **Reading the Squeeze:** Look for zero-line compression (low volatility). Expansion and color shifts indicate the release phase.

### 5. Volume Foot Oscillator
**Description:** Analyzes net market delta and volume clusters.
- **Settings:** Toggle between `Strongest Stack` and `Total Delta` modes.

### 6. Dashboard Layout Engine
**Description:** Manage your workspace with total flexibility.
- **Tab Spawning:** Use the global `(+)` button in the header to add new modules.
- **Window Snapping:** Drag tab headers to split the screen vertically or horizontally.

---

## SCANNER: Market Discovery
**Description:** A futuristic honeycomb-grid visualizing hundreds of cryptocurrency pairs simultaneously.
- **Honeygrid Logic:** Each hex tile glows based on a composite "Market Score" (RVOL + Momentum + Order Flow).
- **Categorized Filters:** Hex-styled chips for `Core`, `Technical`, `Order Flow`, and `Volatility`.
- **60m Previews:** Hover over any tile for 400ms to see a historical candlestick preview overlay.

---

## BACKTESTER: Validation Engine
**Description:** Institutional-grade simulation environment.
- **GT-Score Dashboard:** Every backtest displays the SIB's primary composite fitness metric `GT = (μ·ln(z)·R²)/σ_d`, measuring return quality, statistical significance, equity consistency, and downside risk in one number.
- **Square Root Impact Law:** Slippage uses `Impact = σ·π·√(Q/V)` — the institutional standard (Almgren/Bouchaud) modeling concave market impact based on volatility (σ), order footprint (Q/V), and a permanent impact coefficient (π=0.1).
- **14-Period True Range ATR:** Volatility is a proper rolling average of True Range (accounting for gap risk), not a single-bar approximation.
- **Liquidity Thresholds:** Penalizes trades that consume >5% of historical candle volume.
- **CVaR Circuit Breaker:** Monitors tail risk in real-time. If the Conditional Value-at-Risk (99% confidence) exceeds 15% of equity, the engine force-liquidates all positions and halts trading for a cooldown period. Circuit breaker events appear as red markers in the Execution Warnings.
- **Monte Carlo Analysis:** After a backtest completes, run 1000-iteration trade reshuffling or bootstrap resampling to test if your strategy's equity curve is sequence-dependent. Produces a Probability Cone (5th–95th percentile bands) and reports ruin probability and sequence risk score.
- **Fractional-Kelly Sizing:** Enable Kelly mode to let the engine dynamically scale position sizes based on the strategy's running win rate and payoff ratio. Uses Half-Kelly by default (conservative). The Leverage Stress-Tester shows how your edge degrades as leverage increases.
- **Triple Barrier Exits:** Breakora implements a robust exit framework by default:
  - **Take-Profit (3x ATR):** Dynamic profit capture scaled to current market volatility.
  - **Stop-Loss (1.5x ATR):** Immediate risk containment.
  - **Time Barrier:** Force-exit after 50 bars to prevent capital lock-up.
  - Barriers update every bar using **current** ATR — acts as a trailing stop that adapts to volatility changes.
- **Meta-Labeling Probability Layer:** Rather than executing every signal blindly, the engine optionally trains a secondary logistic classifier on your strategy's past trades.
  - The model uses your trading history (win streaks, rolling ATR, drawdowns) to predict the probability that the next signal will be profitable.
  - Position size is linearly scaled via a sigmoid curve based on confidence: `size = base_size * P(succcess)`.
  - Signals with `< 30%` confidence are ignored entirely.
- **Signal Quality Index:** Every backtest computes a Spearman Rank IC measuring signal predictive power. Quality is classified as `strong` (IC>0.10), `meaningful` (>0.05), `weak` (>0.02), or `noise`. A rolling IC decay monitor flags if your signal is degrading over time.
- **Three-File Sandbox (AlphaForge):** The GP evolution engine operates in a Git-versioned sandbox:
  - `program.md` — Locked optimization objective (metrics, constraints, asset class). Cannot be modified at runtime.
  - `train.py` — The GP writes generated strategy code here. Each generation produces a new version.
  - `prepare.py` — Immutable evaluator scoring strategies against GT-Score and constraint gates.
  - Every improvement is Git-committed with the score; failures are hard-reset. Full lineage via SHA history.
- **Walk-Forward Analysis:** Uses sequential rolling Train/Test windows to discover if strategy parameters are mathematically fragile or possess true predictive edge.
  - **WFE Diagnostic:** Each fold computes Walk-Forward Efficiency (OOS vs IS annualized return). The system auto-classifies your strategy as `Robust` (green), `Regime Shift` (amber), or `Flawed / Overfitting` (red).
  - **KS Drift Test:** Kolmogorov-Smirnov test per fold flags if in-sample and out-of-sample return distributions have statistically diverged (p < 0.05).

---

## ALPHA FORGE: Autonomous GP
### Alpha Forge (Discovery Hub)
The Alpha Forge is an autonomous Genetic Programming (GP) environment that "evolves" trading strategies over thousands of generations. Unlike standard backtesting, where you provide the rules, the Forge *discovers* the rules that survive your specified physics.

- **Configuration**: Set the Symbol, Timeframe, and Market Rules (Maker/Taker fees, Slippage).
- **The Informer (Directive)**: A real-time plain-English summary of your chosen "physics" to ensure transparency.
- **IS/OOS Validation**: You can specify an In-Sample (IS) ratio. The engine evolves strategies on the IS data and automatically validates them on the Out-of-Sample (OOS) data to prevent curve-fitting.
- **Evolution Console**: Once triggered, you are automatically moved to the console to watch real-time fitness progression.
- **Error Awareness**: If a run fails (e.g., missing data), a prominent red "ENGINE FAILURE" banner will explain the cause.
- **Evolutionary Loop:**
    1. **Rule-Based Configuration:** Set the "Basic Rules" (Symbol, Timeframe, Fees, Slippage, OOS Ratio) before evolution begins.
    2. **The Informer (Directive):** A plain-English summary of the selected settings (e.g., *"Evolving BTC/15m with 0.1% fees and 70% In-Sample data"*).
    3. **Fitness Competition:** Every strategy is backtested using these "Realistic Physics". Top survivors reach the leaderboard.
    4. **Selection & mutation:** Top survivors are crossed and mutated to form the next generation.

#### Technical Parameters:
- **GT-Score formula:** `GT = (μ · ln(z) · R²) / σ_d` — a composite fitness function embedding anti-overfitting directly into the search phase. Rewards mean return (μ), statistical significance (ln(z)), equity consistency (R²), and penalizes downside deviation (σ_d). Tree bloat is controlled via parsimony pressure.
- **GP Primitives:** Math operators (`add`, `sub`, `mul`, `div`, `where`, `cross`) and Data handles (`close`, `rsi`, `macd`, `vol`).
- **Hall of Fame:** The top 10 unique "Species" are permanently archived for deployment.

#### Interaction & Configuration:
- **Configuration Tab:** Your control center for setting physical constraints (Fees, Slippage) and population dynamics.
- **AI Strategy Designer (Optional):** Describe your "Market Edge" in words to optionally seed the initial population with specific logic.
- **Leaderboard:** Track top-ranked surviving genomes in real-time.
- **Evolution Console:** Monitor generation logs and fitness curves (Best/Avg/Worst).
- **Genome Inspector:** Dive into the forensics of a specific strategy's DNA and performance.

---

## HIVE-TECH WIKI: Infrastructure
- **Contextual Help:** Click the `(?)` buttons throughout the app to jump directly to the relevant Wiki article.
- **Singleton Pattern:** The Wiki behaves as a singleton workspace to ensure your help context is never fragmented.
- **Beehive Design System:** All interactive elements (`hex-button`, `hex-nav-clip`) follow the unified visual tokens defined in the master `index.css`.

***Note:** This document is the definitive source of truth for the Breakora platform.*
