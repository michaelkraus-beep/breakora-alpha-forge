# Breakora - Living Architecture & Project State

This document is the living state of the Breakora project. It is autonomously updated by the AI agent to reflect the current, exact implementation of the codebase.

## 1. Backend & Data Integration
- **Persistance Engine:** PostgreSQL (via `asyncpg`) running asynchronously with SQLAlchemy 2.0.
- **Data Models:** `WikiArticle` model for dynamic help content storage.
- **Sync Scripts:** Dedicated standalone Python utilities (e.g., `backend/add_scanner_article.py`, `backend/sync_wiki.py`, and specifically `backend/sync_user_manual.py`) to systematically parse markdown resources like the `USER_MANUAL.md` and upsert them as distinct articles in the database.
- **Financial Data Pipeline:** High-speed real-time aggregation from Binance WebSockets, merged systematically with deep historical REST backfills (via reverse proxy).
- **Backtesting Data Pipeline:** Hybrid storage model using local partitioned Parquet files for high-speed sequential OHLCV historical reads, alongside PostgreSQL for persisting backtest metadata, execution logs, and computed performance metrics.

## 2. API & Routing
- **Active Endpoints:**
  - `GET /api/wiki/index`: Retrieves table-of-contents metadata for the Wiki.
  - `GET /api/wiki/article/{slug}`: Pulls the specific markdown content for a requested article.
  - `GET /api/binance/klines`: Custom proxy endpoint to fetch deep historical data without CORS restrictions.
- **WebSocket Streaming:** Native async WebSockets in FastAPI serving raw, unfiltered tick data directly into the React client.

## 3. Frontend & Dynamic Layout
- **Current Stack:** React 19 (Vite), Tailwind CSS v4 with custom Beehive Design System (`index.css` hex utilities), and `lucide-react` aesthetics.
- **FlexLayout Engine:** Full integration of `flexlayout-react` for complete draggability, custom window spawning, and pane management.
- **Singleton Tab Management:** The layout strictly enforces logic to keep the `WikiTab` as a globally unique, single instance tracking cross-component `open-wiki` dispatch events. Clicking contextual help dynamically focuses the tab or spawns it if closed.
- **Dynamic Headers:** `DashboardLayout.tsx` programmatically maps active tabs (Charts, Tape, Orderbook) to designated Wiki slugs and injects `ContextualHelp` `(?)` buttons seamlessly into their native FlexLayout tab headers.
- **Views:** Top-level application routing uses a strictly typed `View` union (`'DASHBOARD' | 'SCANNER' | 'BACKTESTER'`), rendering entirely isolated, dedicated full-screen workspaces for each domain.

## 4. Features & Modules
- **Market Scanner:**
  - Active real-time grid rendering market dynamics across hundreds of pairs simultaneously.
  - **Hex UI:** Strict adherence to Hexagon-themed filters and chips layout.
  - **API Protection:** Engineered a robust 400ms debounce on the symbol hover state. This isolates rapid-fire UI swiping from dispatching redundant historical data proxy requests, directly preventing HTTP 429 Rate Limits.
- **Candlestick & Footprint Charting:**
  - Dedicated engine (`CandlestickChart.tsx`) driven by the specialized `useBinanceStream` hook.
  - Generates volume footprints and utilizes ML integration (`@tensorflow/tfjs`) for Imbalance/Absorption detection.
  - **Volume Profile:** A dynamic 'Visible Range Volume Profile' overlay sporting a customizable `Resolution (Bins)` setting mapped to an asynchronous UI slider (scaling 10-300 increments).
- **Hive-Tech Wiki System:**
  - Embedded, high-tech `react-markdown` viewer populated dynamically from the backend database.
  - Implements an aesthetic `HexWikiNav.tsx` sidebar navigation.
  - Distributed `ContextualHelp.tsx` trigger buttons exist on multiple components, ensuring deep-linked jumps straight to domain-specific documentation (like the Market Scanner).
- **AI-Powered Quant Backtester:**
  - Dedicated full-screen `BACKTESTER` workspace utilizing `flexlayout-react` for configuration, Results Dashboards, and Walk-Forward Analysis panels.
  - **Single "EXECUTE BACKTEST" Button:** Intelligent merged workflow — auto-fetches data (Phase 1/2), then runs simulation (Phase 2/2). Eliminates the previous confusing dual-button layout (form follows function).
  - Driven by a custom event-driven, bar-by-bar matching engine (Python, pandas/numpy) ensuring strict temporal isolation and realistic execution.
  - **Self-Healing Data Layer:** Implemented on-the-fly OHLCV aggregation. If a requested timeframe (e.g., 1h, 1d) is missing from the store, the system automatically aggregates it from the stored 1m base data and caches the result for future runs.
  - **Square Root Impact Law:** Institutional-grade slippage via `Impact = σ·π·√(Q/V)` (Almgren/Bouchaud). Replaces legacy linear model. Configurable permanent impact coefficient (π=0.1 for crypto).
  - **Proper 14-Period ATR:** True Range = max(H-L, |H-prevC|, |L-prevC|) with 14-bar rolling average. Feeds into slippage model and future Triple Barrier exits.
  - **GT-Score in Results:** The SIB's primary composite fitness metric `(μ·ln(z)·R²)/σ_d` is now computed and displayed in every standard backtest result, not just AlphaForge.
  - **CVaR Circuit Breaker:** Tail-risk monitoring computes Conditional Value-at-Risk (99% confidence) every 60 bars. When CVaR exceeds the 15% threshold, all positions are force-liquidated and trading suspends for a configurable cooldown period.
  - **Monte Carlo Sequence Risk:** 1000-iteration trade reshuffling and bootstrap resampling with Probability Cone visualization (5th/25th/50th/75th/95th percentile bands). Includes ruin probability and sequence risk scoring. API: `POST /api/backtester/monte-carlo`.
  - **Fractional-Kelly Position Sizing:** Dynamic optimal bet sizing using the Kelly Criterion with configurable safety fraction (default Half-Kelly). Rolling window adapts to recent win rate and payoff ratio. Includes Leverage Stress-Tester API (`POST /api/backtester/kelly-stress-test`) showing return/drawdown degradation across Kelly fractions.
  - **Feature Engineering Pipeline:** Pre-computation of features (e.g. fractional differentiation, Hurst exponent) required by the GP engine and the meta-labeling layer.
  - **Meta-Labeling Probability Layer:** Standard signal generates direction (BUY/SELL); an online logistic regression model (trained continuously on trade outcomes using market microstructure features like ATR quantiles, win streaks, and volume profiles) predicts P(Signal Success). Trade size is scaled via sigmoid mapping of this probability. Trades below confidence threshold are skipped.
  - **Triple Barrier Exits:** ATR-scaled take-profit (3×ATR), stop-loss (1.5×ATR), and time barrier (50 bars). Barriers recalculate every bar using **current** ATR for trailing-stop behavior. Checked BEFORE signal evaluation. Trades tagged with exit reason.
  - **Signal Quality Index (Rank IC):** Spearman Rank IC computed from trade conviction vs realized returns. Rolling IC with sliding window detects signal decay. Trend classified as `strengthening`, `stable`, `mild_decay`, or `severe_decay`. Visible in Results Dashboard and via API `GET /api/backtester/signal-quality/{run_id}`.
  - **Ensemble HRP Allocation:** Hierarchical Risk Parity applied to a single symbol's strategy ensemble. Instead of cross-asset, Breakora clusters varying GP-generated strategies by return equivalence to create an optimally weighted, diversified meta-strategy resistant to localized parameter decay.
  - **Capacity Surface (3D WebGL):** True orbital 3D mesh rendering of parameter robustness via `react-plotly.js`. Plots X/Y strategic parameters against Z-axis performance (e.g. GT-Score) to ensure configurations sit on resilient plateaus rather than overfitted ridges.
  - **Alpha Mirror Mapping:** In-Sample and Out-of-Sample equity curves normatively scaled (Z-scored) and laid geometrically over one another to instantly visualize structural divergence and sequence-risk onset post-training.
  - **SIB Color Scope (CSS Design Tokens):** Comprehensive `--sib-*` CSS custom properties defining institutional semantic colors for all SIB modules: diagnostic classification, barrier outcomes, signal quality bands, Monte Carlo percentiles, Kelly zones, circuit breaker states. Includes utility classes: `.sib-badge`, `.sib-status-dot`, `.sib-accent-bar`, `.sib-cb-banner`.
  - **Three-File Sandbox Architecture:** Git-versioned, file-isolated strategy evaluation. `program.md` (locked objective contract), `train.py` (mutable GP output), `prepare.py` (immutable evaluator with GT-Score + constraint gating). `loop.py` orchestrates the Git commit/reset lifecycle — each improvement is committed, failures are hard-reset. Full lineage tracking via SHA history.
  - **Unified Execution Physics:** Standardized slippage modeling, exact maker/taker fee application, and liquidity filters across the Backtester and the Alpha Forge engine.
- **Walk-Forward Analysis Engine:**
  - Standalone Optuna-driven optimization engine focused on maximizing Sharpe Ratio on expanding Train windows to prevent curve-fitting.
  - Employs purely causal indicators (native pandas ATR) and completely vectorized, slippage-integrated performance testing using the Square Root Impact Law.
  - **Walk-Forward Efficiency (WFE):** Computes annualized OOS return / annualized IS return per fold. Automatic diagnostic classification: `Robust` (WFE>0.6), `Regime Shift` (high variance), or `Flawed Implementation` (WFE<0.3, overfitting).
  - **KS Drift Testing:** Kolmogorov-Smirnov test per fold comparing IS vs OOS return distributions to detect statistically significant model breakdown (p<0.05).
  - Seamlessly integrated directly into the React `BACKTESTER` workspace via a persistent Streamlit iframe rendering.
- **AlphaForge (Rule-Based Evolution Hub):**
  - [x] **Alpha Forge Unification**: Unified configuration with realistic physics (fees, slippage).
  - [x] **Evolution Start Fix**: Standardized routing and added immediate failure transparency to the console.
  - [x] **Rule-Based Directive**: Plain-English evolution summary for user transparency.
  - [x] **IS/OOS Metrics**: Integrated Out-of-Sample validation directly into the GP fitness cycle.
  - [ ] **Automated Seeding**: Injecting AI-translated strategy ideas into the initial population.
  - [ ] **Live Execution Bridge**: Signal emission from best-of-breed candidates.
  - **Persistence:** Automatic generation logging (`GenerationLog`) and strategy archiving (`StrategyGenome`) with `config_snapshot` metadata stored in PostgreSQL.
  - **Frontend:** Refined three-panel workspace:
    - **Configuration:** Deterministic rule-setting and optional AI strategy seeding.
    - **Evolution Console:** Progressive progress tracking and fitness curves.
    - **Leaderboard:** Ranking surviving strategies by reward-to-risk adjusted "GT-Score".

## 5. Beehive Design System
- **Architecture:** Global CSS design tokens in `src/index.css` providing reusable hex-clip utilities.
- **Utilities:** `honeycomb-bg` (SVG hex pattern via `::before`), `hex-card`, `hex-button`, `hex-input`, `hex-stat-box`, `hex-section-badge`, `hex-nav-clip`.
- **Applied Across:** Navigation bar (`App.tsx`), Backtester (`ConfigPanel.tsx`, `BacktesterResults.tsx`, `BacktesterWorkspace.tsx`), Dashboard (`DashboardLayout.tsx`, `TickerHeader.tsx`, `OrderBookView.tsx`, `TradeTape.tsx`), Wiki (`WikiTab.tsx`, `HexWikiNav.tsx`), Scanner filters (`MarketScanner.tsx` — original source of hex DNA).
- **Typography:** `Orbitron` (headings), `JetBrains Mono` (numbers — clean `0` rendering), `Inter`/`Outfit` (body).
- **Color System:** Cyan `#22D3EE` (primary), Purple `#A855F7` (high-intensity), Amber `#F59E0B` (warnings), Emerald `#10B981` (positive) on zinc-950 `#09090B` base.

## 6. Deprecated / Removed
- **Redundant State UI (Vertical Resolution):** The explicit "Vertical Resolution (Bars)" native form input was removed from the `horizontal_volume_bars` explicit drawing tools menu. It was decoupled in favor of consolidating resolution control directly to the globally synced `Resolution (Bins)` slider for the Visible Range Volume Profile. This prevents severe state desyncs and duplicated visual inputs.
- **Dual Execute Buttons (Backtester):** The separate "FETCH DATA" and "RUN BACKTEST" buttons in `ConfigPanel.tsx` were removed and merged into a single intelligent "EXECUTE BACKTEST" button that handles both phases sequentially. This follows the "form follows function" principle — users no longer need to decide which button to press first.
