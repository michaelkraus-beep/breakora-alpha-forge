import numpy as np
import pandas as pd
import scipy.cluster.hierarchy as sch

def get_inverse_variance_weight(cov, sort_ix):
    """
    Calculate inverse-variance weight for a subset of items.
    """
    ivp = 1.0 / np.diag(cov.iloc[sort_ix, sort_ix])
    ivp /= ivp.sum()
    return ivp

def get_cluster_variance(cov, c_items):
    """
    Calculate variance of a cluster.
    """
    cov_slice = cov.iloc[c_items, c_items]
    w = get_inverse_variance_weight(cov, c_items)
    return np.dot(np.dot(w, cov_slice), w)

def get_quasi_diag(link):
    """
    Sort clustered items by distance.
    """
    link = link.astype(int)
    sort_ix = pd.Series([link[-1, 0], link[-1, 1]])
    num_items = link[-1, 3]
    while sort_ix.max() >= num_items:
        sort_ix.index = range(0, sort_ix.shape[0] * 2, 2)
        df0 = sort_ix[sort_ix >= num_items]
        i = df0.index
        j = df0.values - num_items
        sort_ix[i] = link[j, 0]
        df0 = pd.Series(link[j, 1], index=i + 1)
        sort_ix = pd.concat([sort_ix, df0]).sort_index()
        sort_ix.index = range(sort_ix.shape[0])
    return sort_ix.tolist()

def get_rec_bipart(cov, sort_ix):
    """
    Recursive bisection for capital allocation.
    """
    w = pd.Series(1.0, index=sort_ix)
    c_items = [sort_ix]
    while len(c_items) > 0:
        c_items = [i[j:k] for i in c_items for j, k in ((0, len(i) // 2), (len(i) // 2, len(i))) if len(i) > 1]
        for i in range(0, len(c_items), 2):
            c_items0 = c_items[i]
            c_items1 = c_items[i + 1]
            c_var0 = get_cluster_variance(cov, c_items0)
            c_var1 = get_cluster_variance(cov, c_items1)
            alpha = 1 - c_var0 / (c_var0 + c_var1)
            w[c_items0] *= alpha
            w[c_items1] *= 1 - alpha
    return w

def calculate_hrp_weights(returns: pd.DataFrame) -> dict:
    """
    Calculate Hierarchical Risk Parity weights for an ensemble of strategies.
    
    Args:
        returns: DataFrame where columns are strategy names/IDs and rows are period returns.
        
    Returns:
        Dictionary of strategy -> float weight.
    """
    if len(returns.columns) < 2:
        return {col: 1.0 for col in returns.columns}
        
    # 1. Covariance Matrix & Correlation
    cov = returns.cov()
    corr = returns.corr()
    
    # 2. Distance Matrix
    # distance measure D(x, y) = sqrt(0.5*(1 - rho(x, y)))
    dist = ((1 - corr) / 2.0)**0.5
    dist = dist.fillna(0) # handle div by zero if variance is 0
    
    # Fill diagonal with 0s strictly
    np.fill_diagonal(dist.values, 0.0)
    
    # Convert true distance matrix for linkage
    import scipy.spatial.distance as ssd
    p_dist = ssd.squareform(dist.values, checks=False)
    
    # 3. Linkage
    link = sch.linkage(p_dist, method='single')
    
    # 4. Quasi-Diagonalization
    sort_ix = get_quasi_diag(link)
    
    # 5. Recursive Bisection
    hrp_w = get_rec_bipart(cov, sort_ix)
    
    # Map back to column names
    res = {returns.columns[i]: hrp_w[i] for i in hrp_w.index}
    
    return res

if __name__ == "__main__":
    # Test example
    np.random.seed(42)
    # 4 strategies
    ret = pd.DataFrame(np.random.randn(100, 4) * 0.01 + 0.001, columns=['strat1', 'strat2', 'strat3', 'strat4'])
    w = calculate_hrp_weights(ret)
    print("Test HRP Weights:", w)
