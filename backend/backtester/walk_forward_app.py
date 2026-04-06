import streamlit as st
import asyncio
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# Streamlit config (must be first)
st.set_page_config(page_title="Walk-Forward Analysis Engine", layout="wide")

import sys
import os
# Ensure backend modules are reachable
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from backend.backtester.walk_forward.engine import WalkForwardEngine
from backend.backtester.walk_forward.strategies.atr_momentum import ATRMomentumStrategy

st.title("Walk-Forward Analysis Engine")
st.markdown("Institutional-grade backtesting strictly preventing curve-fitting via rolling Train/Test evaluation.")

# --- SIDEBAR ---
with st.sidebar:
    st.header("Engine Parameters", help="See Wiki Chapter: 'Walk-Forward Settings Context' for an encyclopedic breakdown.")
    symbol = st.text_input("Asset Ticker", value="BTCUSDT")
    timeframe = st.selectbox("Timeframe", ["1m", "5m", "15m", "1h", "4h", "1d"], index=5)
    
    col1, col2 = st.columns(2)
    start_date = col1.date_input("Start Date", value=datetime(2022, 1, 1), help="The very beginning of the overall historical data slice.")
    end_date = col2.date_input("End Date", value=datetime.today(), help="The end of the data slice.")
    
    st.subheader("Rolling Folds")
    train_months = st.number_input("Train Window (months)", min_value=1, max_value=60, value=12, help="How many months the engine is allowed to 'observe' to optimize its parameters. A wider window captures structural macro trends.")
    test_months = st.number_input("Test / OOS Window (months)", min_value=1, max_value=24, value=3, help="How many months the engine must 'blind trade' using the discovered parameters to prove they aren't curve-fitted.")
    
    st.subheader("Optimization Settings")
    n_trials = st.number_input("Optuna Trials per Fold", min_value=5, max_value=1000, value=30, help="The number of genetic permutations tested per block. Higher trials maximize in-sample Sharpe but dramatically increase compute time.")
    
    st.subheader("Capital & Details")
    initial_cal = st.number_input("Initial Capital", value=10000.0, help="Starting simulated equity.")
    
    run_btn = st.button("RUN ANALYSIS", type="primary", use_container_width=True)

# --- EXECUTION ---
if run_btn:
    start_ms = int(datetime.combine(start_date, datetime.min.time()).timestamp() * 1000)
    end_ms = int(datetime.combine(end_date, datetime.min.time()).timestamp() * 1000)
    
    engine = WalkForwardEngine(
        symbol=symbol,
        timeframe=timeframe,
        start_ms=start_ms,
        end_ms=end_ms,
        initial_capital=initial_cal,
        train_months=train_months,
        test_months=test_months
    )
    
    with st.spinner("Executing Walk-Forward Folds (Strict Sharpe Optimization)... Please wait, CPU is throttled to prevent system lockup."):
        # We need an async loop since Streamlit is sync
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            # 1. Run full Walk-Forward
            st.toast("Starting Walk-Forward execution...")
            wf_result = loop.run_until_complete(engine.run_walk_forward(ATRMomentumStrategy, n_trials=n_trials))
            
            # 2. To demonstrate curve-fitting, run a SINGLE massive optimization window on the WHOLE dataset (Traditional Over-Fitted)
            st.toast("Generating Traditional Over-optimized curve for comparison...")
            df_full = loop.run_until_complete(engine.load_data())
            # Optimize on entire dataset
            best_overfit_params = loop.run_until_complete(engine.optimize_fold(df_full, ATRMomentumStrategy, n_trials=n_trials * 2))
            # Test on entire dataset
            trad_result = engine.run_vectorized_backtest(df_full, ATRMomentumStrategy, best_overfit_params)
            
        except Exception as e:
            st.error(f"Error during execution: {e}")
            st.stop()
        finally:
            loop.close()

    # --- DASHBOARD ---
    st.success("Analysis Complete!")
    
    wf_total_return = wf_result['total_return'] * 100
    trad_total_return = trad_result['total_return'] * 100
    degradation = (trad_total_return - wf_total_return)  # Percentage points lost in reality
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Realistic OOS Return (Walk-Forward)", f"{wf_total_return:.2f}%", help="The authentic performance derived exclusively from trading on blind, unseen Test evaluation data. This is what you would have likely experienced in live markets.")
    col2.metric("Over-fitted Pipe Dream (Traditional)", f"{trad_total_return:.2f}%", delta=f"{trad_total_return - wf_total_return:.2f}% illusory", delta_color="inverse", help="The illusory performance obtained when optimizing parameters perfectly against the entire dataset with full hindsight. Basic backtesters show this.")
    col3.metric("Return Degradation", f"{degradation:.2f} percentage points", help="The absolute difference between the Over-fitted dream and the Walk-Forward reality. A massive spread warning signifies the strategy is mathematically fragile and heavily curve-fit.")
    
    st.subheader("Performance Curves", help="See Wiki: 'Walk-Forward Engine: Advanced Validation'")
    
    fig = go.Figure()
    # Walk-Forward Curve
    dates_wf = pd.date_range(start=start_date, periods=len(wf_result['global_equity']), freq='D') # Approximate dates if we don't return them directly
    # Better approach: map actual dates from folds
    # We will use simple indices if dates aren't perfectly aligned
    fig.add_trace(go.Scatter(y=wf_result['global_equity'], mode='lines', name='Walk-Forward OOS Equity', line=dict(color='blue', width=2)))
    
    # Traditional Curve
    fig.add_trace(go.Scatter(y=trad_result['equity_curve'], mode='lines', name='Traditional Fitted Equity', line=dict(color='red', dash='dash')))
    
    fig.update_layout(title="Equity Curve Comparison", xaxis_title="Time Steps", yaxis_title="Capital (USD)", template="plotly_dark")
    st.plotly_chart(fig, use_container_width=True)
    
    st.subheader("Optuna Fold Log")
    log_df = pd.DataFrame(wf_result['fold_logs'])
    if not log_df.empty:
        # format dates
        log_df['train_start'] = log_df['train_start'].dt.strftime('%Y-%m-%d')
        log_df['train_end'] = log_df['train_end'].dt.strftime('%Y-%m-%d')
        log_df['test_end'] = log_df['test_end'].dt.strftime('%Y-%m-%d')
        
        log_df['oos_return'] = (log_df['oos_return'] * 100).round(2).astype(str) + "%"
        log_df['oos_sharpe'] = log_df['oos_sharpe'].round(2)
        
        st.dataframe(log_df, use_container_width=True)
