import httpx
import asyncio
import json

async def test():
    url = "http://localhost:8000/api/evolution/start"
    payload = {
        "symbol": "btcusdt",
        "timeframe": "1m",
        "pop_size": 100,
        "generations": 20,
        "maker_fee": 0.001,
        "taker_fee": 0.001,
        "slippage_bps": 1.0,
        "initial_capital": 10000.0,
        "position_size_pct": 0.1,
        "market_type": "spot",
        "is_oos_ratio": 0.7
    }
    
    async with httpx.AsyncClient() as client:
        try:
            print(f"Hitting {url}...")
            res = await client.post(url, json=payload)
            print(f"Status Code: {res.status_code}")
            print(f"Response: {res.text}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test())
