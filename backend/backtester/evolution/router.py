from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
import json
import uuid
import time
import asyncio
from typing import List, Dict, Any
from pydantic import BaseModel
import numpy as np

from database import get_db
from models import Candle
from .models import StrategyGenome, EvolutionRun, GenerationLog, StrategyTrialLog
from .gp_engine import GPEngine

import pandas as pd

router = APIRouter(tags=["Evolution"])

@router.get("/health")
async def evolution_health():
    return {"status": "ok", "module": "evolution_engine"}

# Background task state (in a real app, use Celery/Redis, but this is fine for now)
active_runs: dict[str, dict] = {}

class EvolutionStartRequest(BaseModel):
    symbol: str
    timeframe: str
    pop_size: int = 100
    generations: int = 20
    cx_prob: float = 0.5
    mut_prob: float = 0.2
    
    # Realistic Execution Parameters
    maker_fee: float = 0.001
    taker_fee: float = 0.001
    slippage_bps: float = 1.0
    initial_capital: float = 10000.0
    position_size_pct: float = 0.1
    market_type: str = 'spot'
    
    # Validation
    is_oos_ratio: float = 0.7  # 70% In-Sample

from utils import aggregate_1m_to_interval
from market_engine import INTERVAL_MS
from .features import compute_frac_diff, compute_hurst

async def fetch_historical_data_for_evolution(session: AsyncSession, symbol: str, timeframe: str) -> pd.DataFrame:
    """Fetches historical candles (aggregating from 1m) and prepares indicator dataframe."""
    sym = symbol.upper()
    interval_ms = INTERVAL_MS.get(timeframe)
    if not interval_ms:
        raise ValueError(f"Unknown timeframe: {timeframe}")
        
    mins_per_candle = interval_ms // 60_000
    # Fetch enough 1m candles to satisfy the request (1000 candles * mins_per_candle)
    fetch_limit = 1000 * mins_per_candle
    
    query = select(Candle).where(
        Candle.symbol == sym,
        Candle.interval == '1m'
    ).order_by(Candle.time.desc()).limit(fetch_limit)
    
    result = await session.execute(query)
    rows_1m = result.scalars().all()
    
    if not rows_1m:
        raise ValueError(f"No 1m candle data found in DB for {symbol}")
        
    # Aggregate to the target interval
    aggregated = aggregate_1m_to_interval(rows_1m, interval_ms)
    
    # We need exactly 1000 candles (if available) for the training set
    aggregated_subset = aggregated[-1000:]
    
    df = pd.DataFrame([{
        "time": c["time"],
        "open": c["open"],
        "high": c["high"],
        "low": c["low"],
        "close": c["close"],
        "volume": c["volume"]
    } for c in aggregated_subset])
    
    # Calculate base indicators manually to remove pandas_ta dependency
    df['returns'] = df['close'].pct_change().fillna(0)
    
    # RSI
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['rsi'] = (100 - (100 / (1 + rs))).fillna(50)
    
    # MACD
    ema_fast = df['close'].ewm(span=12, adjust=False).mean()
    ema_slow = df['close'].ewm(span=26, adjust=False).mean()
    df['macd'] = ema_fast - ema_slow
    df['macdsignal'] = df['macd'].ewm(span=9, adjust=False).mean()
    
    # ATR
    high_low = df['high'] - df['low']
    high_close = (df['high'] - df['close'].shift()).abs()
    low_close = (df['low'] - df['close'].shift()).abs()
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    df['atr'] = true_range.rolling(14).mean().fillna(0)
    
    # Volatility
    df['volatility'] = df['returns'].rolling(14).std().fillna(0)
    
    # Feature Engineering Pipeline (P3)
    df['frac_diff'] = compute_frac_diff(df['close'], d=0.4, threshold=1e-4)
    df['hurst'] = compute_hurst(df['close'], max_lag=20)
        
    return df

async def _run_evolution_task(run_id: str, req: EvolutionStartRequest):
    """Background task to run the DEAP GP Engine."""
    if run_id not in active_runs:
        active_runs[run_id] = {}
    print(f"Starting evolution run {run_id}")
    try:
        from database import AsyncSessionLocal
        async with AsyncSessionLocal() as session:
            # Create Run record
            db_run = EvolutionRun(
                run_id=run_id,
                symbol=req.symbol.upper(),
                timeframe=req.timeframe,
                population_size=req.pop_size,
                generations_target=req.generations,
                config=req.model_dump()
            )
            session.add(db_run)
            await session.commit()
            
            # Fetch data
            df = await fetch_historical_data_for_evolution(session, req.symbol, req.timeframe)
            
            # Setup GP
            engine = GPEngine(df, config=req.model_dump())
            
            active_runs[run_id]["status"] = "running"
            
            # We must yield to the event loop since DEAP is synchronous CPU-bound
            # Best way: run in executor
            loop = asyncio.get_running_loop()
            
            async def save_gen_log(gen, best_fit, avg_fit, worst_fit):
                async with AsyncSessionLocal() as log_session:
                    log = GenerationLog(
                        run_id=run_id,
                        generation=gen,
                        best_fitness=float(best_fit),
                        avg_fitness=float(avg_fit),
                        worst_fitness=float(worst_fit)
                    )
                    log_session.add(log)
                    await log_session.commit()

            def generation_callback(gen, best_fit, avg_fit, worst_fit):
                # Update memory for real-time polling
                loop.call_soon_threadsafe(
                    lambda: active_runs[run_id].setdefault("history", []).append({
                        "gen": gen,
                        "fitness": float(best_fit),
                        "avg_fitness": float(avg_fit),
                        "worst_fitness": float(worst_fit)
                    })
                )
                # Persist to DB in background
                asyncio.run_coroutine_threadsafe(save_gen_log(gen, best_fit, avg_fit, worst_fit), loop)
            
            pop, hof, logbook = await loop.run_in_executor(None, lambda: engine.run(generation_callback=generation_callback))
            
            # Evolution finished! Post-process HallOfFame
            best_fitness = 0.0
            for idx, ind in enumerate(hof):
                fitness = ind.fitness.values[0]
                best_fitness = max(best_fitness, fitness)
                
                expr_str = str(ind)
                
                try:
                    func = engine.toolbox.compile(expr=ind)
                    signal_arr = func(
                        df['close'].values, df['returns'].values, df['rsi'].values,
                        df['macd'].values, df['macdsignal'].values, df['atr'].values,
                        df['volatility'].values, df['volume'].values,
                        df['frac_diff'].values, df['hurst'].values
                    )
                    # Map rule: > 0.1 is LONG, < -0.1 is SHORT, else FLAT
                    positions = np.zeros_like(signal_arr, dtype=int)
                    positions = np.where(signal_arr > 0.1, 1, positions)
                    positions = np.where(signal_arr < -0.1, -1, positions)
                    
                    # ── REALISTIC PHYSICS (POST-PROCESS) ──
                    trades = np.abs(np.diff(positions))
                    cost_rate = req.taker_fee + (req.slippage_bps / 10000.0)
                    costs = trades * cost_rate
                    
                    data_returns = df['returns'].values
                    # Align with GP Engine logic: signal T -> enter T+1
                    strat_returns = (positions[:-1] * data_returns[1:]) - costs
                    
                    # Full dataset metrics (or IS only? usually we show Full on leaderboard)
                    total_return = np.prod(1 + strat_returns) - 1.0
                    equity_curve = np.cumprod(1 + strat_returns) * 10000 
                    
                    from .fitness import calc_drawdown
                    max_drawdown = calc_drawdown(equity_curve)
                    
                    winning_trades = len([r for r in strat_returns if r > 0])
                    total_trades = len([r for r in list(strat_returns) if r != 0])
                    win_rate = (winning_trades / total_trades) if total_trades > 0 else 0.0
                    
                    mean_ret = np.mean(strat_returns)
                    std_ret = np.std(strat_returns)
                    # Note: Using full length for post-process stats
                    sharpe = (mean_ret / (std_ret + 1e-9)) * np.sqrt(365 * 24 * (60 / (INTERVAL_MS[req.timeframe]/60000))) 
                except Exception as ex:
                    print("Error calculating stats:", ex)
                    sharpe, total_return, max_drawdown, win_rate = 0.0, 0.0, 0.0, 0.0
                
                # Pass engine rules to post-processor
                genome = StrategyGenome(
                    genome_id=f"{run_id}_hof_{idx}",
                    expression=expr_str,
                    symbol=req.symbol.upper(),
                    timeframe=req.timeframe,
                    run_id=run_id,
                    generation=req.generations,
                    fitness=float(fitness),
                    sharpe=float(sharpe),
                    total_return=float(total_return),
                    max_drawdown=float(max_drawdown),
                    win_rate=float(win_rate),
                    dsr_passed=True, 
                    status="candidate",
                    parent_ids="evolution",
                    # Metadata for the UI to know what rules were used
                    config_snapshot=json.dumps(req.model_dump())
                )
                session.add(genome)
                
            db_run.status = "completed"
            db_run.completed_at = int(time.time() * 1000)
            db_run.best_fitness = best_fitness
            db_run.generations_completed = req.generations
            
            await session.commit()
            active_runs[run_id]["status"] = "completed"
            
    except Exception as e:
        print(f"Evolution run failed: {e}")
        import traceback
        traceback.print_exc()
        if run_id in active_runs:
            active_runs[run_id]["status"] = "failed"
            active_runs[run_id]["error"] = str(e)
            
        from database import AsyncSessionLocal
        async with AsyncSessionLocal() as session:
            stmt = select(EvolutionRun).where(EvolutionRun.run_id == run_id)
            res = await session.execute(stmt)
            db_run = res.scalar_one_or_none()
            if db_run:
                db_run.status = "failed"
                await session.commit()


@router.post("/start")
async def start_evolution(req: EvolutionStartRequest, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    print(f"[API] Evolution Start Request: {req.symbol} @ {req.timeframe}")
    run_id = f"ev_run_{uuid.uuid4().hex[:8]}"
    active_runs[run_id] = {
        "status": "initializing",
        "symbol": req.symbol,
        "timeframe": req.timeframe,
        "generations_completed": 0,
        "generations_target": req.generations
    }
    
    background_tasks.add_task(_run_evolution_task, run_id, req)
    
    return {"status": "started", "run_id": run_id}

@router.get("/status/{run_id}")
async def get_evolution_status(run_id: str, db: AsyncSession = Depends(get_db)):
    # First check memory
    if run_id in active_runs:
        return active_runs[run_id]
        
    # Check DB
    stmt = select(EvolutionRun).where(EvolutionRun.run_id == run_id)
    res = await db.execute(stmt)
    run = res.scalar_one_or_none()
    if run:
        # Fetch history from GenerationLog too
        hist_stmt = select(GenerationLog).where(GenerationLog.run_id == run_id).order_by(GenerationLog.generation)
        hist_res = await db.execute(hist_stmt)
        history = hist_res.scalars().all()
        
        return {
            "status": run.status,
            "generations_completed": run.generations_completed,
            "generations_target": run.generations_target,
            "history": [
                {
                    "gen": h.generation,
                    "fitness": h.best_fitness,
                    "avg_fitness": h.avg_fitness,
                    "worst_fitness": h.worst_fitness
                } for h in history
            ]
        }
        
    raise HTTPException(status_code=404, detail="Run not found")

@router.get("/genome/{genome_id}")
async def get_genome_details(genome_id: str, db: AsyncSession = Depends(get_db)):
    stmt = select(StrategyGenome).where(StrategyGenome.genome_id == genome_id)
    res = await db.execute(stmt)
    genome = res.scalar_one_or_none()
    
    if not genome:
        raise HTTPException(status_code=404, detail="Genome not found")
        
    return {
        "genome_id": genome.genome_id,
        "expression": genome.expression,
        "symbol": genome.symbol,
        "timeframe": genome.timeframe,
        "fitness": genome.fitness,
        "sharpe": genome.sharpe,
        "total_return": f"{genome.total_return*100:.1f}%",
        "max_drawdown": f"{genome.max_drawdown*100:.1f}%",
        "win_rate": f"{genome.win_rate*100:.1f}%",
        "dsr_passed": genome.dsr_passed,
        "status": genome.status,
        "generation": genome.generation
    }

@router.get("/leaderboard")
async def get_leaderboard(db: AsyncSession = Depends(get_db)):
    stmt = select(StrategyGenome).order_by(desc(StrategyGenome.fitness)).limit(50)
    res = await db.execute(stmt)
    genomes = res.scalars().all()
    
    return [
        {
            "genome_id": g.genome_id,
            "expression": g.expression,
            "symbol": g.symbol,
            "timeframe": g.timeframe,
            "fitness": g.fitness,
            "status": g.status,
            "generation": g.generation
        } for g in genomes
    ]
