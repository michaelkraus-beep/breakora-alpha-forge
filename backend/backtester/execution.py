import math
from dataclasses import dataclass

@dataclass
class ExecutionConfig:
    maker_fee: float = 0.001       # 0.1% for spot
    taker_fee: float = 0.001       # 0.1% for spot
    maker_fee_perp: float = 0.0002 # 0.02% for USDT-M
    taker_fee_perp: float = 0.0004 # 0.04% for USDT-M
    slippage_base_bps: float = 1.0 # Base spread slippage in basis points
    liquidity_threshold: float = 0.05  # 5% of bar volume max
    market_type: str = 'spot'      # 'spot' or 'perp'
    permanent_impact_coeff: float = 0.1  # π — permanent impact coefficient (~0.1 for crypto)

def calculate_dynamic_slippage(
    order_size_usd: float,
    bar_volume_usd: float,
    atr: float,
    current_price: float,
    base_slippage_bps: float = 1.0,
    pi: float = 0.1
) -> float:
    """
    Square Root Impact Law (Almgren/Bouchaud institutional standard).
    
    Total slippage = base_spread + market_impact
    Where market_impact = σ * π * √(Q/V)
    
    - σ (sigma): daily volatility proxy = ATR / price
    - π (pi): permanent impact coefficient (default 0.1 for crypto)
    - Q: order size in USD
    - V: bar volume in USD (quote volume)
    
    Returns slippage as a fraction of price (e.g., 0.001 = 0.1%).
    """
    # Base spread component (always present — bid/ask crossing cost)
    base_spread = base_slippage_bps / 10000.0

    if bar_volume_usd <= 0 or current_price <= 0:
        return base_spread  # Fallback: spread only, no impact calc possible

    # Volatility proxy: ATR as fraction of price
    sigma = atr / current_price

    # Volume ratio (order footprint relative to market)
    q_over_v = order_size_usd / bar_volume_usd

    # Square Root Impact Law: Impact = σ * π * √(Q/V)
    market_impact = sigma * pi * math.sqrt(q_over_v)

    return base_spread + market_impact

def check_liquidity(order_size_usd: float, bar_volume_usd: float, threshold: float = 0.05) -> tuple[bool, str]:
    """Returns (is_valid, reason). Rejects if order_size > threshold * bar_volume."""
    if bar_volume_usd <= 0:
        return False, "Zero volume in bar"
        
    ratio = order_size_usd / bar_volume_usd
    if ratio > threshold:
        return False, f"Order size ({order_size_usd:.2f}) exceeds {threshold*100}% of bar volume ({bar_volume_usd:.2f})"
        
    return True, "Valid"

def calculate_fill_price(
    order_side: str,  # 'buy' or 'sell'
    bar_open: float,
    slippage_fraction: float
) -> float:
    """
    Fill price for market orders. Orders placed on bar N execute at bar N+1 OPEN.
    Buy: open * (1 + slippage). Sell: open * (1 - slippage).
    NEVER use mid-price, close, or any intra-bar price.
    """
    if order_side.lower() == 'buy':
        return bar_open * (1 + slippage_fraction)
    elif order_side.lower() == 'sell':
        return bar_open * (1 - slippage_fraction)
    else:
        raise ValueError(f"Unknown order side: {order_side}")
