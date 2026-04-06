import asyncio
import sys
import os

# Add the 'backend' directory to sys.path to find database.py, models.py, etc.
sys.path.append(os.path.join(os.getcwd(), 'backend'))

from database import AsyncSessionLocal
from models import Candle
from sqlalchemy import select, func

async def check_db():
    try:
        async with AsyncSessionLocal() as s:
            # Check for specifically 'btcusdt' '15m' candles
            stmt = select(func.count(Candle.id)).where(Candle.symbol == 'btcusdt', Candle.interval == '15m')
            res = await s.execute(stmt)
            btc_15m_count = res.scalar()
            
            # Check total counts per interval
            stmt = select(Candle.interval, func.count(Candle.id)).group_by(Candle.interval)
            res = await s.execute(stmt)
            interval_counts = res.all()
            
            print(f"BTCUSDT 15m Count: {btc_15m_count}")
            print("Total Counts per interval:")
            for interval, count in interval_counts:
                print(f" - {interval}: {count}")
    except Exception as e:
        print(f"DB Check Error: {e}")

if __name__ == "__main__":
    asyncio.run(check_db())
