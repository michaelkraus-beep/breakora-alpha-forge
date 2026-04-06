from collections import deque

def aggregate_1m_to_interval(rows_1m: list, interval_ms: int) -> list[dict]:
    """
    Group rows by bucket (floor of time / interval_ms) and merge OHLCV + footprint.
    Returns list of candle dicts sorted by time asc.
    """
    buckets: dict[int, dict] = {}

    for row in rows_1m:
        bucket_time = (row.time // interval_ms) * interval_ms
        if bucket_time not in buckets:
            buckets[bucket_time] = {
                "time": bucket_time,
                "open": row.open,
                "high": row.high,
                "low": row.low,
                "close": row.close,
                "volume": row.volume,
                "isClosed": row.is_closed,
                "footprint": {}
            }
            # Merge initial footprint
            if row.footprint:
                for price_str, level in row.footprint.items():
                    buckets[bucket_time]["footprint"][price_str] = {
                        "price": level.get("price", float(price_str)),
                        "buyVolume": level.get("buyVolume", 0),
                        "sellVolume": level.get("sellVolume", 0),
                        "delta": level.get("delta", 0),
                    }
        else:
            b = buckets[bucket_time]
            b["high"] = max(b["high"], row.high)
            b["low"] = min(b["low"], row.low)
            b["close"] = row.close
            b["volume"] += row.volume
            b["isClosed"] = row.is_closed

            # Merge footprint
            if row.footprint:
                for price_str, level in row.footprint.items():
                    if price_str not in b["footprint"]:
                        b["footprint"][price_str] = {
                            "price": level.get("price", float(price_str)),
                            "buyVolume": level.get("buyVolume", 0),
                            "sellVolume": level.get("sellVolume", 0),
                            "delta": level.get("delta", 0),
                        }
                    else:
                        existing = b["footprint"][price_str]
                        existing["buyVolume"] += level.get("buyVolume", 0)
                        existing["sellVolume"] += level.get("sellVolume", 0)
                        existing["delta"] += level.get("delta", 0)

    return sorted(buckets.values(), key=lambda c: c["time"])
