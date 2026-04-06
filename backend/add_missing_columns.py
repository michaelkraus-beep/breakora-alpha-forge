"""
Migration script: Add 'git_hash' and 'hypothesis' columns to 'strategy_genomes'.
These columns were added to the SQLAlchemy model but never migrated in the database.
Safe to run multiple times (uses IF NOT EXISTS).
"""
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
        columns_to_add = [
            ("git_hash", "VARCHAR"),
            ("hypothesis", "VARCHAR"),
        ]
        for col_name, col_type in columns_to_add:
            print(f"Adding '{col_name}' column to 'strategy_genomes'...")
            try:
                await conn.execute(text(
                    f"ALTER TABLE strategy_genomes ADD COLUMN IF NOT EXISTS {col_name} {col_type};"
                ))
                print(f"  OK: '{col_name}' added (or already exists).")
            except Exception as e:
                print(f"  ERROR adding '{col_name}': {e}")
    await engine.dispose()
    print("Migration complete.")

if __name__ == "__main__":
    asyncio.run(apply_migration())
