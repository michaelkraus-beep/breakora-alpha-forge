import numpy as np
import scipy.stats as stats

def calc_drawdown(equity_curve):
    """Calculates max drawdown from an equity curve series."""
    if equity_curve is None or len(equity_curve) < 2:
        return 0.0
    
    peak = equity_curve[0]
    max_dd = 0.0
    
    for equity in equity_curve:
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak if peak > 0 else 0
        if dd > max_dd:
            max_dd = dd
            
    return max_dd

def downside_deviation(returns, minimum_acceptable_return=0.0):
    """Calculates downside deviation (denominator of Sortino)."""
    if len(returns) < 2:
        return 0.0001 # Small non-zero default
    
    downside_returns = [r - minimum_acceptable_return for r in returns if r < minimum_acceptable_return]
    if not downside_returns:
        return 0.0001
        
    sq_downside_returns = np.square(downside_returns)
    dd = np.sqrt(np.mean(sq_downside_returns))
    return dd if dd > 0 else 0.0001

def z_score(returns):
    """Calculates the Z-score of the mean return."""
    if len(returns) < 2:
        return 0.0001
        
    mean = np.mean(returns)
    std = np.std(returns)
    if std == 0:
        return 0.0001
        
    n = len(returns)
    return (mean / std) * np.sqrt(n)

def r_squared_equity(equity_curve):
    """
    Calculates R^2 of the equity curve against a straight line.
    Measures how consistent/smooth the growth is.
    """
    if equity_curve is None or len(equity_curve) < 3:
        return 0.0
        
    n = len(equity_curve)
    x = np.arange(n)
    y = np.array(equity_curve)
    
    # Fit linear regression
    slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
    
    return r_value ** 2

def gt_score(returns, equity_curve, tree_depth, max_depth=17):
    """
    Composite Fitness Function (GT-Score)
    GT-Score = (μ * ln(max(z, 2.718)) * R^2) / σ_d
    """
    if returns is None or len(returns) < 2:
        return -100.0 # Heavy penalty for zero trades
        
    returns_arr = np.array(returns)
    mu = np.mean(returns_arr)
    
    if mu <= 0:
        return mu * 100 # Penalize negative returns heavily
        
    z = z_score(returns_arr)
    # Ensure ln(z) is positive, min bounded to 1 (e^1 = 2.718)
    ln_z = np.log(max(z, np.e))
    
    r2 = r_squared_equity(equity_curve)
    sigma_d = downside_deviation(returns_arr)
    
    score = (mu * ln_z * r2) / sigma_d
    
    # Parsimony pressure (Bloat control)
    if tree_depth > max_depth:
        penalty_factor = (tree_depth - max_depth) * 0.1
        score = score * (1.0 - min(penalty_factor, 0.99))
        
    return score

def deflated_sharpe_ratio(winner_returns, all_trial_sharpes, num_trials):
    """
    Calculates the Deflated Sharpe Ratio (DSR) to control for multiple testing bias.
    If the DSR is > 0.95 (95% confidence), it passes.
    For simplicity, returns the threshold Sharpe required.
    """
    if num_trials < 2 or not all_trial_sharpes:
        return 0.5 # Default low threshold if not enough data
        
    sharpe_variance = np.var(all_trial_sharpes) if len(all_trial_sharpes) > 1 else 0.05
    
    # Estimate expected maximum Sharpe ratio based on extreme value theory
    # E[max(SR)] = SR_mean + sqrt(var) * ( (1-gamma)*inv_norm(1-1/N) + gamma*inv_norm(1-1/(N*e)) )
    # A simplified heuristic approximation for the threshold (Bailey & Lopez de Prado)
    
    mean_sharpe = np.mean(all_trial_sharpes)
    
    # The expected maximum SR increases logarithmically with the number of trials
    euler_mascheroni = 0.5772
    
    if num_trials > 1:
        max_z = stats.norm.ppf(1 - 1.0 / num_trials)
        # Add a buffer based on variance
        expected_max_sr = mean_sharpe + np.sqrt(sharpe_variance) * (max_z + euler_mascheroni / (max_z + 1e-6))
    else:
        expected_max_sr = mean_sharpe
        
    # We take the actual returns of the winner to compute skew and kurtosis
    # which adjust the required threshold.
    winner_returns_arr = np.array(winner_returns)
    if len(winner_returns_arr) > 3:
        skew = stats.skew(winner_returns_arr)
        kurtosis = stats.kurtosis(winner_returns_arr)
        
        # Penalize negative skewness and high kurtosis (fat tails)
        # Note: Scipy kurtosis is excess kurtosis (normal = 0)
        risk_adjustment = 1.0
        if skew < 0:
            risk_adjustment += abs(skew) * 0.1
        if kurtosis > 0:
            risk_adjustment += kurtosis * 0.05
            
        return expected_max_sr * risk_adjustment
        
    return expected_max_sr

def check_dsr_pass(winner_sharpe, winner_returns, all_trial_sharpes, num_trials):
    """Returns True if the strategy passes the DSR hurdle."""
    hurdle = deflated_sharpe_ratio(winner_returns, all_trial_sharpes, num_trials)
    return winner_sharpe > hurdle
