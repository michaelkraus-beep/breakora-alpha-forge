import numpy as np
import pandas as pd

def get_weights_ffd(d, threshold):
    """
    Computes the weights for the Fixed-Width Window Fractional Differentiation (FFD).
    d : fractional differentiation order (e.g. 0.4)
    threshold : weight cutoff threshold
    """
    w = [1.]
    k = 1
    while True:
        w_new = -w[-1] / k * (d - k + 1)
        if abs(w_new) < threshold:
            break
        w.append(w_new)
        k += 1
    return np.array(w[::-1]).reshape(-1, 1)

def compute_frac_diff(series: pd.Series, d: float = 0.4, threshold: float = 1e-4) -> pd.Series:
    """
    Computes fractionally differenced series.
    Preserves memory (unlike integer diff) while making series stationary.
    """
    weights = get_weights_ffd(d, threshold)
    width = len(weights)
    
    df = pd.DataFrame(series)
    res = pd.Series(index=series.index, dtype=float)
    
    # Needs to iterate, could be optimized with convolve but this is robust for NaN
    # We use valid convolution since we want aligned boundaries
    arr = df.iloc[:, 0].fillna(method='ffill').values
    
    if len(arr) < width:
        return res  # not enough data
        
    diffed = np.convolve(arr, weights.flatten(), mode='valid')
    
    # Align the output: mode='valid' returns an array of size len(arr) - width + 1
    # This corresponds to the last elements of the series
    res.iloc[width-1:] = diffed
    
    return res.fillna(0.0)

def compute_hurst(series: pd.Series, max_lag: int = 20) -> pd.Series:
    """
    Rolling Hurst Exponent using a simple variance ratio approach.
    H < 0.5: Mean-reverting
    H = 0.5: Random walk
    H > 0.5: Trending
    """
    # Calculate rolling Hurst. 
    # Since rolling regression per bar is slow in python, we'll implement a vectorized proxy 
    # or a fast numba/numpy approach.
    # A fast variance ratio proxy: std(Returns_at_lag_L) / (sqrt(L) * std(Returns_at_lag_1))
    # Hurst ~ 0.5 + 0.5 * log2( VR )  approximate.
    
    # We will use lag 1 and lag max_lag. 
    # This is a highly simplified but O(n) rolling proxy for the Hurst Exponent.
    
    returns_1 = series.pct_change()
    returns_L = series.pct_change(max_lag)
    
    window = max_lag * 2 # rolling window
    
    roll_std_1 = returns_1.rolling(window).std()
    roll_std_L = returns_L.rolling(window).std()
    
    # VR = Var(L) / (L * Var(1)) => ratio of standard deviations:
    # std(L) / ( sqrt(L) * std(1) )
    
    eps = 1e-9
    vr = (roll_std_L) / (np.sqrt(max_lag) * roll_std_1 + eps)
    
    # Proxy mapping to Hurst:
    # If VR = 1, H=0.5
    # If VR > 1, H>0.5
    # If VR < 1, H<0.5
    
    proxy_hurst = 0.5 + 0.5 * np.log2(vr.replace({0: np.nan, np.inf: np.nan}).fillna(1.0))
    proxy_hurst = proxy_hurst.clip(0, 1) # bound between 0 and 1
    
    return proxy_hurst.fillna(0.5)

