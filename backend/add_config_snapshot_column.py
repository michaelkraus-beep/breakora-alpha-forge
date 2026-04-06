import os
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql+asyncpg://postgres:breakora@localhost:5432/postgres"
)

async def apply_migration():
    engine = create_async_engine(DATABASE_URL)
    async with engine.begin() as conn:
        print("Adding 'config_snapshot' column to 'strategy_genomes'...")
        try:
            await conn.execute(text("ALTER TABLE strategy_genomes ADD COLUMN IF NOT EXISTS config_snapshot JSONB;"))
            print("Successfully added 'config_snapshot' column.")
        except Exception as e:
            print(f"Error adding column: {e}")
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(apply_migration())
