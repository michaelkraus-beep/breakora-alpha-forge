import asyncio
import uuid
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import AsyncSessionLocal
from .router import _run_evolution_task, EvolutionStartRequest

# Initialize scheduler
scheduler = AsyncIOScheduler()

async def cron_evolution_job():
    """
    Triggered by the cron scheduler.
    Picks a target and starts a background evolution task.
    """
    print("Executing scheduled autonomous evolution cycle...")
    
    # In a full system, we might query the DB for active symbols 
    # and evolve the ones that haven't been updated recently.
    # For now, we'll run it on the primary symbol 'btcusdt'.
    target_symbol = "btcusdt"
    
    req = EvolutionStartRequest(
        symbol=target_symbol,
        timeframe="15m",
        pop_size=100,
        generations=10,
        cx_prob=0.5,
        mut_prob=0.2
    )
    
    run_id = f"auto_evo_{uuid.uuid4().hex[:8]}"
    
    # The _run_evolution_task handles its own DB session and async execution
    # we just fire it off. Since this is running in APScheduler, we can directly await or start it.
    try:
        await _run_evolution_task(run_id, req)
        print(f"Autonomous evolution cycle {run_id} completed successfully.")
    except Exception as e:
        print(f"Autonomous evolution cycle failed: {e}")

def start_scheduler():
    """
    Called during FastAPI lifespan startup to register cron jobs.
    """
    # Schedule to run every 6 hours (0, 6, 12, 18)
    # For testing, we could use e.g. CronTrigger(minute="*") 
    scheduler.add_job(
        cron_evolution_job,
        trigger=CronTrigger(hour="*/6"),
        id="six_hour_evolution",
        name="Main Evolution Cycle",
        replace_existing=True
    )
    
    scheduler.start()
    print("Evolution scheduler started.")

def stop_scheduler():
    """
    Called during FastAPI lifespan shutdown.
    """
    scheduler.shutdown()
    print("Evolution scheduler stopped.")
