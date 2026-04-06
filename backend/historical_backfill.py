"""
historical_backfill.py
======================
Background service that populates the 1m candle database with historical data
from the Binance REST API.

Strategy:
  1. On startup, immediately fetch the last 24h of 1m klines for every
     (symbol, market_type) pair and upsert them into the DB.
  2. Then slowly walk backwards to 4 weeks, 1000-candle chunks at a time,
     with a 2-second pause between requests to avoid rate-limiting.
  3. Each chunk is checked first — if we already have >= 900 rows for that
     time window we skip it (idempotent).
  4. Fetched candles have empty footprint dicts; real footprint data is
     added by the live MarketEngine stream for candles captured in real-time.
"""

import asyncio
import httpx
from sqlalchemy import select, func
from database import AsyncSessionLocal
from models import Candle

BINANCE_REST = {
    'spot': 'https://api.binance.com/api/v3/klines',
    'perp': 'https://fapi.binance.com/fapi/v1/klines',
}
CHUNK = 1000
DELAY_S = 2.0
FOUR_WEEKS_MS = 4 * 7 * 24 * 60 * 60 * 1000
ONE_MINUTE_MS = 60_000

# Rate-limit / ban recovery constants
MAX_RETRIES = 5
INITIAL_BACKOFF_S = 5.0       # first retry wait
BAN_BACKOFF_S = 120.0         # pause after a 418 IP ban

# Dynamic backfill queue
backfill_queue = asyncio.Queue()
currently_backfilling = set()
backfill_semaphore = asyncio.Semaphore(3)  # Limit to 3 concurrent backfills


def schedule_backfill(symbol: str, market_type: str):
    """External API to trigger a backfill for a new symbol."""
    key = (symbol.lower(), market_type)
    if key not in currently_backfilling:
        print(f"[Backfill] Scheduling new pair: {key}")
        currently_backfilling.add(key)
        backfill_queue.put_nowait(key)


async def fetch_klines(symbol: str, market_type: str, end_time_ms: int, limit: int = CHUNK) -> list[dict]:
    """Fetch up to `limit` 1m klines ending at end_time_ms from Binance REST.

    Implements exponential backoff with proper 429/418 handling to avoid IP bans.
    """
    url = BINANCE_REST.get(market_type, BINANCE_REST['spot'])
    params = {
        'symbol': symbol.upper(),
        'interval': '1m',
        'endTime': end_time_ms,
        'limit': limit,
    }

    for attempt in range(MAX_RETRIES):
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(url, params=params)

                if resp.status_code == 418:
                    # IP temporarily banned — wait the Retry-After or a long default
                    retry_after = int(resp.headers.get("Retry-After", BAN_BACKOFF_S))
                    print(f"[Backfill] 418 IP BAN for {symbol}. Sleeping {retry_after}s (attempt {attempt+1}/{MAX_RETRIES})")
                    await asyncio.sleep(retry_after)
                    continue

                if resp.status_code == 429:
                    # Rate limited — use Retry-After header or exponential backoff
                    retry_after = int(resp.headers.get("Retry-After", INITIAL_BACKOFF_S * (2 ** attempt)))
                    print(f"[Backfill] 429 Rate Limited for {symbol}. Sleeping {retry_after}s (attempt {attempt+1}/{MAX_RETRIES})")
                    await asyncio.sleep(retry_after)
                    continue

                resp.raise_for_status()
                raw = resp.json()

        except httpx.HTTPStatusError:
            # Re-raise after logging so the caller can handle it
            raise
        except Exception as e:
            backoff = INITIAL_BACKOFF_S * (2 ** attempt)
            print(f"[Backfill] Network error fetching {symbol} (attempt {attempt+1}): {e}. Retrying in {backoff}s")
            await asyncio.sleep(backoff)
            continue
        else:
            # Success — parse and return
            candles = []
            for d in raw:
                candles.append({
                    'symbol': symbol.lower(),
                    'market_type': market_type,
                    'interval': '1m',
                    'time': int(d[0]),
                    'open': float(d[1]),
                    'high': float(d[2]),
                    'low': float(d[3]),
                    'close': float(d[4]),
                    'volume': float(d[5]),
                    'is_closed': True,
                    'footprint': {},
                })
            return candles

    # All retries exhausted
    print(f"[Backfill] All {MAX_RETRIES} retries exhausted for {symbol} at endTime={end_time_ms}")
    return []


async def count_rows_in_window(symbol: str, market_type: str, start_ms: int, end_ms: int) -> int:
    async with AsyncSessionLocal() as session:
        stmt = select(func.count()).where(
            Candle.symbol == symbol.lower(),
            Candle.market_type == market_type,
            Candle.interval == '1m',
            Candle.time >= start_ms,
            Candle.time < end_ms,
        )
        result = await session.execute(stmt)
        res = result.scalar()
    return int(res) if res is not None else 0


async def upsert_candles(candles: list[dict]):
    if not candles:
        return
    async with AsyncSessionLocal() as session:
        times = [c['time'] for c in candles]
        stmt = select(Candle).where(
            Candle.symbol == candles[0]['symbol'],
            Candle.interval == '1m',
            Candle.time.in_(times),
        )
        result = await session.execute(stmt)
        existing_map = {row.time: row for row in result.scalars().all()}

        for c in candles:
            existing = existing_map.get(c['time'])
            if existing:
                # Only fill in missing OHLCV; never overwrite real footprint data
                if not existing.footprint:
                    existing.footprint = {}
            else:
                session.add(Candle(
                    symbol=c['symbol'],
                    market_type=c['market_type'],
                    interval='1m',
                    time=c['time'],
                    open=c['open'],
                    high=c['high'],
                    low=c['low'],
                    close=c['close'],
                    volume=c['volume'],
                    is_closed=c['is_closed'],
                    footprint=c['footprint'],
                ))
        await session.commit()


async def backfill_pair(symbol: str, market_type: str):
    import time as _time
    key = (symbol.lower(), market_type)
    currently_backfilling.add(key)
    
    try:
        now_ms = int(_time.time() * 1000)
        limit_ms = now_ms - FOUR_WEEKS_MS

        print(f"[Backfill] Starting for {symbol}/{market_type}")

        # --- Phase 1: last 60m immediately ---
        hour_ms = 60 * 60 * 1000
        start_1h = now_ms - hour_ms

        try:
            klines = await fetch_klines(symbol, market_type, now_ms, 60)
            if klines:
                await upsert_candles(klines)
                print(f"[Backfill] Phase 1 {symbol}: saved {len(klines)} candles up to {now_ms}. Oldest={klines[0]['time']}")
            else:
                print(f"[Backfill] Phase 1 {symbol}: no data found for last hour.")
        except Exception as e:
            print(f"[Backfill] Phase 1 error {symbol}: {e}")

        # --- Phase 2: back to 24 hours ---
        print(f"[Backfill] Phase 1 done for {symbol}. Starting Phase 2 (24h backfill)...")
        day_ms = 24 * 60 * 60 * 1000
        start_24h = now_ms - day_ms
        
        chunk_end = start_1h - 1
        consecutive_errors = 0
        
        while chunk_end > start_24h:
            try:
                existing = await count_rows_in_window(
                    symbol, market_type,
                    max(start_24h, chunk_end - CHUNK * ONE_MINUTE_MS),
                    chunk_end
                )
                if existing >= min(CHUNK, (chunk_end - start_24h) // ONE_MINUTE_MS) * 0.9:
                    print(f"[Backfill] Skipping Phase 2 {symbol} window ending {chunk_end} ({existing} rows exist)")
                else:
                    klines = await fetch_klines(symbol, market_type, chunk_end, CHUNK)
                    if not klines:
                        break
                    await upsert_candles(klines)
                    print(f"[Backfill] Phase 2 {symbol}: saved {len(klines)} candles. Oldest={klines[0]['time']}")
                
                # Only advance on success
                chunk_end = chunk_end - CHUNK * ONE_MINUTE_MS - 1
                consecutive_errors = 0
                if chunk_end <= start_24h:
                    break
                await asyncio.sleep(DELAY_S)

            except Exception as e:
                consecutive_errors += 1
                backoff = min(INITIAL_BACKOFF_S * (2 ** consecutive_errors), BAN_BACKOFF_S)
                print(f"[Backfill] Phase 2 error {symbol} (x{consecutive_errors}): {e}. Retrying in {backoff}s")
                if consecutive_errors >= MAX_RETRIES:
                    print(f"[Backfill] Phase 2 giving up on {symbol} after {consecutive_errors} consecutive errors")
                    break
                await asyncio.sleep(backoff)

        print(f"[Backfill] Phase 2 done for {symbol}. Starting Phase 3 (slow 4-week fill)...")

        # --- Phase 3: slow walk to 4 weeks ---
        chunk_end = start_24h
        consecutive_errors = 0

        while chunk_end > limit_ms:
            chunk_start = chunk_end - CHUNK * ONE_MINUTE_MS

            try:
                existing = await count_rows_in_window(symbol, market_type, chunk_start, chunk_end)
                if existing >= 900:
                    print(f"[Backfill] Skipping {symbol} window ending {chunk_end} ({existing} rows exist)")
                else:
                    klines = await fetch_klines(symbol, market_type, chunk_end, CHUNK)
                    if klines:
                        await upsert_candles(klines)
                    else:
                        print(f"[Backfill] No more data for {symbol} at {chunk_end}")
                        break

                # Only advance on success
                chunk_end = chunk_start - 1
                consecutive_errors = 0
                await asyncio.sleep(DELAY_S)

            except Exception as e:
                consecutive_errors += 1
                backoff = min(INITIAL_BACKOFF_S * (2 ** consecutive_errors), BAN_BACKOFF_S)
                print(f"[Backfill] Phase 3 error {symbol} window {chunk_end} (x{consecutive_errors}): {e}. Retrying in {backoff}s")
                if consecutive_errors >= MAX_RETRIES:
                    print(f"[Backfill] Phase 3 giving up on {symbol} after {consecutive_errors} consecutive errors")
                    break
                await asyncio.sleep(backoff)

        print(f"[Backfill] Complete for {symbol}/{market_type}")

    finally:
        # Always remove from currently_backfilling so re-backfill is possible
        currently_backfilling.discard(key)


async def run_backfill(initial_pairs: list[tuple[str, str]] = None):
    """Entry point — run initial pairs and then watch the dynamic queue."""
    tasks = []
    if initial_pairs:
        for sym, mkt in initial_pairs:
            schedule_backfill(sym, mkt)
    
    # Worker loop for the dynamic queue
    while True:
        try:
            sym, mkt = await backfill_queue.get()
            
            async def worker(s, m):
                async with backfill_semaphore:
                    try:
                        await backfill_pair(s, m)
                    finally:
                        backfill_queue.task_done()

            tasks.append(asyncio.create_task(worker(sym, mkt)))

        except Exception as e:
            print(f"[Backfill] Queue worker error: {e}")
            await asyncio.sleep(5)
