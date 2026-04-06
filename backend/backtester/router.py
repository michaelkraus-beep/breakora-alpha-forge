import uuid
import os
import asyncio
from datetime import datetime

def debug_log(msg: str):
    try:
        with open(r"f:\breakora-new\backend\backtest_debug.log", "a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat()}] {msg}\n")
    except: pass
from typing import List
from fastapi import APIRouter, BackgroundTasks, HTTPException, Depends
from pydantic import BaseModel

from .schemas import BacktestRequest, BacktestResponse, StrategySchemaResponse, WalkForwardRequest
from .engine import run_backtest, BacktestConfig
from .meta_label import MetaLabelConfig
from .strategies.base import StrategyConfig
from .strategies.sma_cross import SMACrossover
from .strategies.rsi_revert import RSIReversion
from .strategies.bband_break import BollingerBreakout
from .execution import ExecutionConfig
from .data.fetcher import BinanceFetcher
from .data.parquet_store import store_ohlcv, get_available_range
from database import AsyncSessionLocal, get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from .models import BacktestRun, BacktestTrade

router = APIRouter(prefix="/api/backtester", tags=["Backtester"])

AVAILABLE_STRATEGIES = {
    "sma_cross": SMACrossover,
    "rsi_revert": RSIReversion,
    "bband_break": BollingerBreakout
}

@router.get("/strategies", response_model=List[StrategySchemaResponse])
async def get_strategies():
    return [
        {
            "name": name,
            "params": cls.param_schema(),
            "defaults": cls.default_params()
        }
        for name, cls in AVAILABLE_STRATEGIES.items()
    ]

class FetchRequest(BaseModel):
    symbol: str
    timeframe: str
    start_date: str
    end_date: str
    market_type: str = 'spot'

FETCH_JOBS = {}

@router.post("/data/fetch")
async def data_fetch(req: FetchRequest, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    FETCH_JOBS[job_id] = {"progress": "Starting fetch job..."}
    
    async def fetch_job(req: FetchRequest, job_id: str):
        try:
            from .data.fetcher import sync_data_to_db
            start_ms = int(datetime.fromisoformat(req.start_date).timestamp() * 1000)
            end_ms = int(datetime.fromisoformat(req.end_date).timestamp() * 1000)
            
            await sync_data_to_db(req.symbol, req.timeframe, start_ms, end_ms, req.market_type, FETCH_JOBS[job_id])
            
        except Exception as e:
            FETCH_JOBS[job_id]["progress"] = f"Error: {str(e)}"
            import traceback
            traceback.print_exc()

    background_tasks.add_task(fetch_job, req, job_id)
    return {"status": "fetching", "job_id": job_id}

@router.get("/data/fetch-status/{job_id}")
async def data_fetch_status(job_id: str):
    if job_id not in FETCH_JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job_id": job_id, "progress": FETCH_JOBS[job_id]["progress"]}

@router.get("/data/status")
async def data_status(symbol: str, timeframe: str = '1m'):
    rng = await get_available_range(symbol, timeframe)
    if not rng:
        return {"symbol": symbol, "timeframe": timeframe, "available": False}
    return {
        "symbol": symbol, 
        "timeframe": timeframe, 
        "available": True,
        "start_ms": rng[0],
        "end_ms": rng[1]
    }

async def _run_backtest_task(run_id: str, req: BacktestRequest):
    # Set up config
    strategy_config = StrategyConfig(name=req.strategy_name, params=req.strategy_params)
    
    # Merge execution configs
    kwargs = {}
    kwargs['market_type'] = req.market_type
    
    # Correctly assign fees based on whether it is spot or perp
    fee_key_maker = 'maker_fee' if req.market_type == 'spot' else 'maker_fee_perp'
    fee_key_taker = 'taker_fee' if req.market_type == 'spot' else 'taker_fee_perp'
    
    if req.maker_fee is not None: kwargs[fee_key_maker] = req.maker_fee
    if req.taker_fee is not None: kwargs[fee_key_taker] = req.taker_fee
    
    if req.slippage_bps is not None: kwargs['slippage_base_bps'] = req.slippage_bps
    if req.liquidity_threshold is not None: kwargs['liquidity_threshold'] = req.liquidity_threshold
    
    execution_config = ExecutionConfig(**kwargs)
    config = BacktestConfig(
        symbol=req.symbol,
        timeframe=req.timeframe,
        market_type=req.market_type,
        strategy=strategy_config,
        execution=execution_config,
        initial_capital=req.initial_capital,
        start_date=req.start_date,
        end_date=req.end_date,
        position_size_pct=req.position_size_pct,
        # Validation extensions
        is_oos_ratio=req.is_oos_ratio,
        walk_forward_windows=req.walk_forward_windows,
        meta_label=MetaLabelConfig(enabled=req.meta_label_enabled) if req.meta_label_enabled else None
    )    
    try:
        result = await run_backtest(config)
        
        # Save results to DB
        async with AsyncSessionLocal() as session:
            stmt = select(BacktestRun).where(BacktestRun.run_id == run_id)
            res = await session.execute(stmt)
            run_obj = res.scalar_one_or_none()
            if run_obj:
                run_obj.status = 'completed'
                run_obj.metrics = result.metrics
                run_obj.equity_curve = result.equity_curve
                run_obj.warnings = result.warnings
                run_obj.trade_count = len(result.trades)
                run_obj.completed_at = int(datetime.utcnow().timestamp() * 1000)
                
                # Bulk insert trades
                trades_to_insert = []
                for t in result.trades:
                    trades_to_insert.append(BacktestTrade(
                        run_id=run_id,
                        entry_time=t['entry_time'],
                        exit_time=t['exit_time'],
                        side=t['side'],
                        entry_price=t['entry_price'],
                        exit_price=t['exit_price'],
                        size=t['size'],
                        pnl=t['pnl'],
                        pnl_pct=t['pnl_pct'],
                        fee_paid=t['fee_paid'],
                        slippage_cost=t['slippage_cost'],
                        funding_paid=t['funding_paid']
                    ))
                
                session.add_all(trades_to_insert)
                await session.commit()
                debug_log(f"Run {run_id} COMPLETED. Trades: {len(result.trades)}")
    except Exception as e:
        import traceback
        err_msg = traceback.format_exc()
        debug_log(f"Run {run_id} FAILED: {str(e)}\n{err_msg}")
        async with AsyncSessionLocal() as session:
            stmt = select(BacktestRun).where(BacktestRun.run_id == run_id)
            res = await session.execute(stmt)
            run_obj = res.scalar_one_or_none()
            if run_obj:
                run_obj.status = 'failed'
                run_obj.warnings = [str(e)]
                await session.commit()

@router.post("/run", response_model=BacktestResponse)
async def start_backtest(req: BacktestRequest, background_tasks: BackgroundTasks):
    print(f"\n[API] START_BACKTEST CALLED for {req.symbol} ({req.strategy_name})", flush=True)
    run_id = str(uuid.uuid4())
    
    async with AsyncSessionLocal() as session:
        new_run = BacktestRun(
            run_id=run_id,
            symbol=req.symbol,
            timeframe=req.timeframe,
            market_type=req.market_type,
            strategy_name=req.strategy_name,
            strategy_params=req.strategy_params,
            config=req.model_dump(),
            status='running'
        )
        session.add(new_run)
        await session.commit()
    
    background_tasks.add_task(_run_backtest_task, run_id, req)
    
    return BacktestResponse(run_id=run_id, status='running')

@router.get("/status/{run_id}", response_model=BacktestResponse)
async def get_status(run_id: str):
    async with AsyncSessionLocal() as session:
        stmt = select(BacktestRun).where(BacktestRun.run_id == run_id)
        res = await session.execute(stmt)
        run_obj = res.scalar_one_or_none()
        
        if not run_obj:
            raise HTTPException(status_code=404, detail="Run not found")
            
        return BacktestResponse(
            run_id=run_obj.run_id,
            status=run_obj.status,
            metrics=run_obj.metrics,
            warnings=run_obj.warnings
        )

@router.get("/result/{run_id}")
async def get_result(run_id: str):
    async with AsyncSessionLocal() as session:
        stmt = select(BacktestRun).where(BacktestRun.run_id == run_id)
        res = await session.execute(stmt)
        run_obj = res.scalar_one_or_none()
        
        if not run_obj:
            raise HTTPException(status_code=404, detail="Run not found")
            
        stmt_trades = select(BacktestTrade).where(BacktestTrade.run_id == run_id).order_by(BacktestTrade.entry_time.asc())
        res_trades = await session.execute(stmt_trades)
        trades = res_trades.scalars().all()
        
        return {
            "run": {
                "run_id": run_obj.run_id,
                "symbol": run_obj.symbol,
                "timeframe": run_obj.timeframe,
                "strategy_name": run_obj.strategy_name,
                "strategy_params": run_obj.strategy_params,
                "status": run_obj.status,
                "metrics": run_obj.metrics,
                "equity_curve": run_obj.equity_curve,
                "config": run_obj.config,
                "warnings": run_obj.warnings
            },
            "trades": [
                {
                    "entry_time": t.entry_time,
                    "exit_time": t.exit_time,
                    "side": t.side,
                    "entry_price": t.entry_price,
                    "exit_price": t.exit_price,
                    "size": t.size,
                    "pnl": t.pnl,
                    "pnl_pct": t.pnl_pct,
                    "fee_paid": t.fee_paid,
                    "slippage_cost": t.slippage_cost,
                    "funding_paid": t.funding_paid
                } for t in trades
            ]
        }

@router.get("/history")
async def get_history(limit: int = 50):
    async with AsyncSessionLocal() as session:
        stmt = select(BacktestRun).order_by(BacktestRun.created_at.desc()).limit(limit)
        res = await session.execute(stmt)
        runs = res.scalars().all()
        
        return [
            {
                "run_id": r.run_id,
                "symbol": r.symbol,
                "strategy_name": r.strategy_name,
                "status": r.status,
                "metrics": r.metrics,
                "created_at": r.created_at
            } for r in runs
        ]

@router.post("/walk-forward")
async def run_walk_forward_api(req: WalkForwardRequest):
    print(f"\n[API] START WALK-FORWARD CALLED for {req.symbol} ({req.strategy_name})", flush=True)
    
    try:
        from .walk_forward.engine import WalkForwardEngine
        from .walk_forward.strategies.atr_momentum import ATRMomentumStrategy
        
        # Only ATRMomentumStrategy is supported in WF right now, ignore req.strategy_name or map it if more are added
        strategy_class = ATRMomentumStrategy
        
        start_ms = int(datetime.fromisoformat(req.start_date).timestamp() * 1000)
        end_ms = int(datetime.fromisoformat(req.end_date).timestamp() * 1000)
        
        engine = WalkForwardEngine(
            symbol=req.symbol,
            timeframe=req.timeframe,
            start_ms=start_ms,
            end_ms=end_ms,
            initial_capital=req.initial_capital,
            train_months=req.train_months,
            test_months=req.test_months,
            maker_fee=req.maker_fee,
            taker_fee=req.taker_fee,
            slippage_bps=req.slippage_bps,
            market_type=req.market_type,
            position_size_pct=req.position_size_pct
        )
        
        # Run Walk-Forward
        # (Using run_walk_forward directly as it is async)
        wf_result = await engine.run_walk_forward(strategy_class, n_trials=req.n_trials)
        
        # Format the fold_logs so they are JSON serializable
        # Note: dates are already strings from the engine
        formatted_fold_logs = []
        for log in wf_result["fold_logs"]:
            entry = {
                "fold": log["fold"],
                "train_start": str(log["train_start"]),
                "train_end": str(log["train_end"]),
                "test_end": str(log["test_end"]),
                "best_params": log["best_params"],
                "is_sharpe": log.get("is_sharpe", 0),
                "is_return": log.get("is_return", 0),
                "oos_sharpe": log["oos_sharpe"],
                "oos_return": log["oos_return"],
                "wfe": log.get("wfe", 0),
                "ks_statistic": log.get("ks_statistic", 0),
                "ks_p_value": log.get("ks_p_value", 1.0),
                "distribution_drifted": log.get("distribution_drifted", False)
            }
            formatted_fold_logs.append(entry)
            
        wf_result["fold_logs"] = formatted_fold_logs
        
        return {
            "status": "success",
            "result": wf_result
        }
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

class CapacitySurfaceRequest(BaseModel):
    symbol: str
    timeframe: str
    strategy_name: str
    start_date: str
    end_date: str
    param_x_name: str = 'fast_period'
    param_x_min: int = 5
    param_x_max: int = 25
    param_y_name: str = 'slow_period'
    param_y_min: int = 30
    param_y_max: int = 70
    grid_size: int = 15
    market_type: str = 'spot'

@router.post("/capacity-surface")
async def calculate_capacity_surface(req: CapacitySurfaceRequest, db: AsyncSession = Depends(get_db)):
    """Generates a 3D Mesh array for the specified parameter grid."""
    print(f"Calculating Capacity Surface for {req.symbol}...")
    from .data_loader import fetch_historical_data
    from .strategies import SMAStrategy, BollingerBandsStrategy
    
    df = await fetch_historical_data(db, req.symbol, req.timeframe, req.start_date, req.end_date)
    if len(df) == 0:
        raise HTTPException(status_code=400, detail="Not enough data")
        
    StrategyCls = SMAStrategy if req.strategy_name == "sma_cross" else BollingerBandsStrategy
    if req.strategy_name == "bbands" and "period" in req.param_x_name:
        StrategyCls = BollingerBandsStrategy
        
    x_vals = np.linspace(req.param_x_min, req.param_x_max, req.grid_size, dtype=int)
    y_vals = np.linspace(req.param_y_min, req.param_y_max, req.grid_size, dtype=int)
    
    z_matrix = np.zeros((req.grid_size, req.grid_size))
    
    # Engine mockup for fast eval
    from .walk_forward.engine import WalkForwardEngine
    import math
    
    for i, x in enumerate(x_vals):
        for j, y in enumerate(y_vals):
            # Enforce constraints directly
            if req.strategy_name == "sma_cross" and x >= y:
                z_matrix[j][i] = -1.0 # Ridge punishment 
                continue
                
            params = {req.param_x_name: int(x), req.param_y_name: int(y)}
            
            from .walk_forward.engine import BaseWFStrategy, WFStrategyConfig
            # Since fast vectorized isn't perfectly exposed as a generic without engine init, 
            # we'll do an approximation or use a fast evaluator.
            # Using simple close > sma logic to avoid full execution overhead for large mesh:
            try:
                # Fast custom eval
                close = df['close'].values
                if req.strategy_name == "sma_cross":
                    fast = pd.Series(close).rolling(int(x)).mean()
                    slow = pd.Series(close).rolling(int(y)).mean()
                    sigs = np.where(fast > slow, 1, np.where(fast < slow, -1, 0))
                else:
                    # Generic
                    sigs = np.zeros_like(close)
                    
                opens = df['open'].values
                open_ret = np.zeros_like(opens)
                open_ret[1:] = (opens[1:] - opens[:-1]) / opens[:-1]
                pos = pd.Series(sigs).shift(1).fillna(0).values
                str_ret = pos * open_ret
                
                mean_ret = np.mean(str_ret)
                std_ret = np.std(str_ret)
                if std_ret > 0:
                    sharpe = (mean_ret / std_ret) * math.sqrt(365)
                else:
                    sharpe = 0.0
                z_matrix[j][i] = sharpe
            except Exception:
                z_matrix[j][i] = 0.0
                
    return {
        "x_params": x_vals.tolist(),
        "y_params": y_vals.tolist(),
        "z_matrix": z_matrix.tolist(),
        "x_label": req.param_x_name,
        "y_label": req.param_y_name
    }

class HrpEnsembleRequest(BaseModel):
    # run_ids to ensemble together on a single symbol
    run_ids: list[str]

@router.post("/hrp-ensemble")
async def calculate_ensemble_hrp(req: HrpEnsembleRequest, db: AsyncSession = Depends(get_db)):
    """Calculates Hierarchical Risk Parity weights for an ensemble of existing strategies on a single symbol."""
    from .hrp import calculate_hrp_weights
    
    # 1. Fetch runs
    import json
    returns_dict = {}
    
    for rid in req.run_ids:
        query = select(BacktestRun).where(BacktestRun.id == rid)
        result = await db.execute(query)
        run = result.scalar_one_or_none()
        if run and run.metrics:
            metrics = json.loads(run.metrics)
            if "returns" in metrics:
                returns_dict[rid] = metrics["returns"]
                
    if len(returns_dict) < 2:
        raise HTTPException(status_code=400, detail="Not enough valid runs with returns data for HRP Ensemble.")
        
    # Standardize lengths dynamically via pandas
    df = pd.DataFrame(returns_dict).fillna(0)
    
    weights = calculate_hrp_weights(df)
    
    return {"weights": weights}

class MonteCarloRequest(BaseModel):
    run_id: str
    n_iterations: int = 1000
    method: str = "reshuffle"  # "reshuffle" or "bootstrap"


@router.post("/monte-carlo")
async def run_monte_carlo(req: MonteCarloRequest):
    """
    Run Monte Carlo simulation on a completed backtest's trade PnLs.
    Returns probability cone data for visualization.
    """
    from .monte_carlo import reshuffle_trades, bootstrap_resample, probability_cone, monte_carlo_summary
    
    async with AsyncSessionLocal() as session:
        stmt = select(BacktestRun).where(BacktestRun.run_id == req.run_id)
        res = await session.execute(stmt)
        run_obj = res.scalar_one_or_none()
        
        if not run_obj:
            raise HTTPException(status_code=404, detail="Run not found")
        if run_obj.status != 'completed':
            raise HTTPException(status_code=400, detail="Backtest must be completed first")
        
        # Load trades
        stmt_trades = select(BacktestTrade).where(BacktestTrade.run_id == req.run_id).order_by(BacktestTrade.entry_time.asc())
        res_trades = await session.execute(stmt_trades)
        trades = res_trades.scalars().all()
        
        if len(trades) < 5:
            raise HTTPException(status_code=400, detail=f"Need at least 5 trades for Monte Carlo (got {len(trades)})")
    
    trade_pnls = [t.pnl for t in trades]
    initial_capital = run_obj.config.get('initial_capital', 10000.0) if run_obj.config else 10000.0
    
    # Run simulation
    if req.method == "bootstrap":
        simulations = bootstrap_resample(trade_pnls, initial_capital, req.n_iterations)
    else:
        simulations = reshuffle_trades(trade_pnls, initial_capital, req.n_iterations)
    
    cone = probability_cone(simulations)
    summary = monte_carlo_summary(simulations, initial_capital)
    
    # Also return the actual equity curve for overlay
    actual_equity = [initial_capital + sum(trade_pnls[:i+1]) for i in range(len(trade_pnls))]
    
    return {
        "status": "success",
        "method": req.method,
        "cone": cone,
        "summary": summary,
        "actual_equity": actual_equity
    }


@router.post("/kelly-stress-test")
async def kelly_stress_test(run_id: str):
    """
    Leverage Stress-Tester: simulate equity curves at varying Kelly fractions.
    Shows how return and drawdown degrade as leverage increases.
    """
    from .kelly import kelly_degradation_curve
    
    async with AsyncSessionLocal() as session:
        stmt_trades = select(BacktestTrade).where(BacktestTrade.run_id == run_id).order_by(BacktestTrade.entry_time.asc())
        res_trades = await session.execute(stmt_trades)
        trades = res_trades.scalars().all()
        
        if len(trades) < 5:
            raise HTTPException(status_code=400, detail=f"Need at least 5 trades (got {len(trades)})")
        
        stmt_run = select(BacktestRun).where(BacktestRun.run_id == run_id)
        res_run = await session.execute(stmt_run)
        run_obj = res_run.scalar_one_or_none()
        if not run_obj:
            raise HTTPException(status_code=404, detail="Run not found")
    
    trade_dicts = [{"pnl": t.pnl, "pnl_pct": t.pnl_pct} for t in trades]
    initial_capital = run_obj.config.get('initial_capital', 10000.0) if run_obj.config else 10000.0
    
    curve = kelly_degradation_curve(trade_dicts, initial_capital=initial_capital)
    
    return {
        "status": "success",
        "curve": curve
    }


async def get_signal_quality(run_id: str):
    """
    Compute Signal Quality Index (Rank IC + Decay Diagnostic) for a completed backtest.
    Returns overall IC, rolling IC timeseries, and decay trend classification.
    """
    from .signal_quality import compute_signal_quality_from_trades
    
    async with AsyncSessionLocal() as session:
        stmt_trades = select(BacktestTrade).where(BacktestTrade.run_id == run_id).order_by(BacktestTrade.entry_time.asc())
        res_trades = await session.execute(stmt_trades)
        trades = res_trades.scalars().all()
        
        if len(trades) < 10:
            raise HTTPException(status_code=400, detail=f"Need at least 10 trades for IC analysis (got {len(trades)})")
    
    trade_dicts = [{"size": t.size, "pnl_pct": t.pnl_pct, "pnl": t.pnl} for t in trades]
    result = compute_signal_quality_from_trades(trade_dicts)
    
    return {
        "status": "success",
        "signal_quality": result
    }
