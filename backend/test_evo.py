import asyncio
from backtester.evolution.router import _run_evolution_task, EvolutionStartRequest
from database import AsyncSessionLocal
from backtester.evolution.models import EvolutionRun, StrategyGenome
from sqlalchemy import select

async def run_test():
    req = EvolutionStartRequest(
        symbol="btcusdt",
        timeframe="1m",
        pop_size=10,
        generations=2,
        cx_prob=0.5,
        mut_prob=0.2
    )
    import uuid
    run_id = f"test_run_{uuid.uuid4().hex[:8]}"
    
    print(f"Testing _run_evolution_task with {run_id}...")
    await _run_evolution_task(run_id, req)
    
    # Check DB
    async with AsyncSessionLocal() as session:
        stmt = select(EvolutionRun).where(EvolutionRun.run_id == run_id)
        res = await session.execute(stmt)
        run = res.scalar_one_or_none()
        print(f"Run status: {run.status}")
        
        stmt = select(StrategyGenome).where(StrategyGenome.run_id == run_id)
        res = await session.execute(stmt)
        genomes = res.scalars().all()
        print(f"Found {len(genomes)} genomes in Hall of Fame.")
        for g in genomes:
            print(f"  [{g.fitness:.4f}] {g.expression}")

if __name__ == "__main__":
    asyncio.run(run_test())
