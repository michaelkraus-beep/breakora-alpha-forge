"""
Three-File Sandbox: train.py (Template)

This file is the MUTABLE sandbox — the GP engine writes generated
strategy code here. Each generation produces a new version of this file.
The sandbox loop manages versioning via Git commits.

This template shows the expected interface that generated strategies
must implement. The GP engine replaces the `strategy_expression` 
function with its evolved tree code.
"""

import numpy as np
import pandas as pd


def strategy_expression(close, returns, rsi, macd, macdsignal, atr, volatility, volume):
    """
    Generated strategy expression.
    
    This function is REPLACED by the GP engine on each iteration.
    It receives pre-computed indicator arrays and returns a signal array
    where:
        signal > 0.1  → LONG
        signal < -0.1 → SHORT
        else          → FLAT
    
    Args:
        close: np.ndarray — close prices
        returns: np.ndarray — period returns
        rsi: np.ndarray — RSI(14)
        macd: np.ndarray — MACD line
        macdsignal: np.ndarray — MACD signal line
        atr: np.ndarray — ATR(14)
        volatility: np.ndarray — rolling volatility
        volume: np.ndarray — volume
        
    Returns:
        np.ndarray — signal array (same length as inputs)
    """
    # Default: no signal (placeholder replaced by GP)
    return np.zeros_like(close)


# Metadata written by the GP engine
GENERATION = 0
EXPRESSION_STR = "zeros"
PARENT_IDS = []
