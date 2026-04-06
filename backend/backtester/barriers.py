"""
Triple Barrier Exit System.

Implements ATR-scaled dynamic barriers for trade exits:
  1. Upper Barrier (Take-Profit): entry_price + atr_mult * current_atr
  2. Lower Barrier (Stop-Loss):   entry_price - atr_mult * current_atr
  3. Time Barrier:                 max_bars_in_trade

Key: barriers recalculate every bar using CURRENT ATR, not entry ATR.
This creates trailing-stop behavior that adapts to real-time volatility.

Reference: SIB Blueprint Section I.8 — ATR Dynamic Barriers
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class BarrierConfig:
    enabled: bool = False
    tp_atr_mult: float = 3.0       # Take-profit = entry ± tp_mult * ATR
    sl_atr_mult: float = 1.5       # Stop-loss = entry ± sl_mult * ATR
    max_bars: int = 50             # Time barrier: force exit after N bars
    use_trailing_atr: bool = True  # Recalculate barriers with current ATR each bar


@dataclass 
class BarrierState:
    """Tracks barrier state for the current open trade."""
    entry_bar_index: int = 0
    entry_price: float = 0.0
    side: str = ""                 # "long" or "short"
    bars_held: int = 0
    
    def reset(self):
        self.entry_bar_index = 0
        self.entry_price = 0.0
        self.side = ""
        self.bars_held = 0


def check_barriers(
    state: BarrierState,
    config: BarrierConfig,
    current_high: float,
    current_low: float,
    current_close: float,
    current_atr: float,
    entry_atr: float
) -> Optional[dict]:
    """
    Check if any barrier has been hit on the current bar.
    
    Uses current ATR for barrier levels when use_trailing_atr=True,
    otherwise uses the ATR at trade entry.
    
    Args:
        state: Current barrier tracking state
        config: Barrier configuration
        current_high: Bar high price
        current_low: Bar low price
        current_close: Bar close price
        current_atr: ATR at current bar
        entry_atr: ATR at trade entry
        
    Returns:
        None if no barrier hit, otherwise dict with:
            - barrier_type: "take_profit" | "stop_loss" | "time_barrier"
            - exit_price: estimated fill price
            - bars_held: number of bars in trade
    """
    if not config.enabled or state.side == "":
        return None
    
    state.bars_held += 1
    
    # Choose which ATR to use for barrier levels
    atr = current_atr if config.use_trailing_atr else entry_atr
    
    # Prevent zero ATR from creating degenerate barriers
    if atr <= 0:
        atr = entry_atr if entry_atr > 0 else current_close * 0.01
    
    if state.side == "long":
        tp_level = state.entry_price + config.tp_atr_mult * atr
        sl_level = state.entry_price - config.sl_atr_mult * atr
        
        # Take-profit: high touched or exceeded TP level
        if current_high >= tp_level:
            return {
                "barrier_type": "take_profit",
                "exit_price": tp_level,  # Fill at barrier level (conservative)
                "bars_held": state.bars_held,
                "level": tp_level,
                "atr_used": atr
            }
        
        # Stop-loss: low touched or breached SL level
        if current_low <= sl_level:
            return {
                "barrier_type": "stop_loss",
                "exit_price": sl_level,
                "bars_held": state.bars_held,
                "level": sl_level,
                "atr_used": atr
            }
    
    elif state.side == "short":
        tp_level = state.entry_price - config.tp_atr_mult * atr
        sl_level = state.entry_price + config.sl_atr_mult * atr
        
        # Take-profit: low touched TP level
        if current_low <= tp_level:
            return {
                "barrier_type": "take_profit",
                "exit_price": tp_level,
                "bars_held": state.bars_held,
                "level": tp_level,
                "atr_used": atr
            }
        
        # Stop-loss: high touched SL level
        if current_high >= sl_level:
            return {
                "barrier_type": "stop_loss",
                "exit_price": sl_level,
                "bars_held": state.bars_held,
                "level": sl_level,
                "atr_used": atr
            }
    
    # Time barrier: max bars exceeded
    if state.bars_held >= config.max_bars:
        return {
            "barrier_type": "time_barrier",
            "exit_price": current_close,  # Exit at close
            "bars_held": state.bars_held,
            "level": None,
            "atr_used": atr
        }
    
    return None
