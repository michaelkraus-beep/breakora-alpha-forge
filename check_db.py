import asyncio
from database import AsyncSessionLocal
from models import Candle
from sqlalchemy import select, func

async def check_candles():
    async with AsyncSessionLocal() as session:
        # Check counts per symbol and interval
        stmt = select(Candle.symbol, Candle.interval, func.count(Candle.id)).group_by(Candle.symbol, Candle.interval)
        result = await session.execute(stmt)
        rows = result.all()
        print("Candle counts:")
        for symbol, interval, count in rows:
            print(f" - {symbol} {interval}: {count}")

if __name__ == "__main__":
    asyncio.run(check_candles())
