<div align="center">
  <img width="800" alt="Breakora Banner" src="https://github.com/user-attachments/assets/0aa67016-6eaf-458a-adb2-6e31a0763ed6" />
  
  # Breakora 📈
  **The Autonomous Alpha Hub & Strategy Discovery Engine**
</div>

## 🐝 The Beehive Architecture
Breakora is a high-performance, institutional-grade trading terminal built on the **Beehive Design System**. It features a unified hexagonal aesthetic with cyan/purple glow aesthetics, powered by a dynamic window-management system (`flexlayout-react`).

## 🚀 Vision: Rule-First Discovery
Unlike traditional backtesters, Breakora is an **Autonomous Strategy Forge**. It uses Genetic Programming (GP) to discover high-alpha trading logic by evolving mathematical candidate "Genomes" against real-world market friction.

---

## ✨ Core Modules

### 1. Alpha Forge (Discovery Engine)
- **Alpha Forge Evolution Engine**: Autonomous strategy discovery using Genetic Programming (DEAP). Evolve candidates on the fly with real-world physics (fees/slippage) and automatic In-Sample/Out-of-Sample validation.
- **Rule-Based Unification**: Set high-level evolution directives (Market, Execution, Sizing) and let the engine find the optimal mathematical "DNA" to survive those rules.
- **Beehive Dashboard**: Stunning hexagonal UI with real-time evolution telemetry, leaderboard reporting, and a deep genome inspector.

### 2. Quantitative Backtester (Realistic Physics)
A bar-by-bar simulation environment that mirrors real-world execution.
*   **Unified Execution Model**: Accurate modeling of Maker/Taker fees, dynamic slippage, and liquidity thresholds.
*   **Walk-Forward Analysis**: Optuna-driven sequential validation to eliminate curve-fitting and ensure institutional-grade edge.
*   **Self-Healing Data Layer**: Automated on-the-fly aggregation of 1m candle data into any requested higher timeframe.

### 3. Market Honeygrid (Scanner)
A futuristic real-time discovery grid visualizing hundreds of assets simultaneously.
*   **Composite Scoring**: RVOL, Momentum, and Order Flow metrics mapped to hex-tile glow intensities.
*   **Hover-Preview**: Instant 60m candlestick previews with built-in rate-limit protection.

### 4. Advanced Charting & Order Flow
Blending traditional OHLC data with deep volumetric footprint metrics.
*   **Footprint & Delta**: Real-time buy/sell delta tracking at every price level.
*   **ML Integration**: TensorFlow.js-driven Support/Resistance detection and Imbalance identification.
*   **Volume Profile**: Visible Range Volume Profile (VRVP) with customizable resolution.

---

## 🏗️ Tech Stack

**Backend (The Engine)**
*   **FastAPI**: High-performance asynchronous API gateway.
*   **PostgreSQL**: Via `asyncpg` & SQLAlchemy 2.0 (Wiki, Genomes, Trade Logs).
*   **DEAP**: High-speed Genetic Programming core.
*   **Pandas & NumPy**: Optimized vectorized financial math.
*   **APScheduler**: Autonomous evolution scheduling.

**Frontend (The Hive)**
*   **React 19 & Vite**: Modern reactive UI foundation.
*   **Tailwind CSS v4**: Specialized **Beehive** hex-utility system.
*   **FlexLayout-React**: Professional workspace draggability and layout persistence.
*   **Lucide-React**: Streamlined iconography.

---

## 💻 Local Development Setup

### 1. Prerequisites
*   **Node.js** (v18+)
*   **Python** (3.10+)
*   **PostgreSQL** (Active database)

### 2. Backend Setup
```bash
cd backend
python -m venv venv
source venv/Scripts/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### 3. Frontend Setup
```bash
npm install
npm run dev
```

### 4. Wiki Synchronization
To ensure the in-app contextual help is up-to-date, run:
```bash
python backend/sync_user_manual.py
```

---

## 📖 Hive-Tech Wiki
Breakora features a specialized help system. Use the **(?)** buttons throughout the app to jump directly to domain-specific documentation deep-linked into the Wiki database.

*Disclaimer: This software is for educational and analytical purposes. Trading cryptocurrencies carries a high level of risk.*
