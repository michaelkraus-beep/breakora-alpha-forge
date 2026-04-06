

### Q: Explain the 'Alpha Discovery Sandbox' (Three-file isolation of train.py, prepare.py, program.md and the Git commit/reset loop). Also explain the concept of 'Meta-Labeling' as a secondary probability layer for signal execution confidence.
The **Alpha Discovery Sandbox** is a constrained methodological framework designed to allow an AI agent to execute hundreds of autonomous research experiments while strictly preventing it from "cheating," such as artificially inflating its performance by rewriting its own scoring mechanisms [1]. 

To enforce this security, the sandbox relies on a rigid **Three-File Architecture**:
*   **`program.md` (Goal Setting):** A file containing the human-defined mission, constraints, and operational rules for the agent [2, 3].
*   **`train.py` (Implementation):** This serves as the actual "sandbox" and is the **only file the AI agent is permitted to modify** [2, 3]. All trading strategy logic, mathematical formulas, and code generation happen exclusively within this editable script [2, 3].
*   **`prepare.py` (Metric Definition):** This is the **immutable (locked), read-only evaluation script** [2, 3]. It calculates the objective scoring functions (like the Sharpe Ratio or GT-Score) to ensure the AI's work is evaluated entirely objectively without any interference from the agent [2, 3].

This architecture operates via an autonomous **Git-Based "Commit or Reset" Loop** (often referred to as the 5-Minute Micro-Cycle) [4, 5]. The AI formulates a hypothesis, rewrites the code in `train.py`, and runs a backtest [6, 7]. The locked `prepare.py` script then objectively scores the result [6, 7]. **If the new formula improves the metric, the system autonomously commits the code to the Git history** [6, 7]. **If it fails, generates an error, or exceeds a strict 5-minute time budget, it instantly triggers a `git reset`** to roll `train.py` back to its previous working state [6-8]. This forces the AI to find mathematically efficient improvements rather than relying on bloated code, and allows the agent to begin a new loop without any human intervention [6, 8].

**Meta-Labeling** is an advanced machine learning technique that acts as a secondary probability layer, decoupling a trading signal's *direction* from its *size* to drastically improve a strategy's precision [9, 10]. 
*   **The Primary Model:** Evaluates market data to determine the basic direction of the trade (e.g., generating a Long or Short signal) [9, 10]. Because primary models are often optimized for high recall (capturing all potential chances), they frequently generate false positives [10].
*   **The Secondary Model (Meta-Label):** Acts as an intelligent risk gate by analyzing current market conditions to **predict the probability that the primary model's signal will actually succeed** [9-11]. 

Instead of blindly executing every primary signal, the system passes the meta-model's predicted probability through a sigmoid or step function to determine the exact bet size [9]. **If the meta-model calculates a low probability of successâ€”such as when the broader market regime turns hostileâ€”it dynamically reduces the bet size down to zero** [9, 12]. This effectively "switches off" the underperforming strategy until conditions improve, filtering out weak trades, minimizing losses, and heavily protecting portfolio capital [9-11].

### Q: Detail the mathematical formulation and significance of the 'GT-Score' (Golden Ticket). Break down the variables (return mean, log of trades z, R^2, downside deviation) and explain its role as a statistical gate alongside the 'DSR' (Deflated Sharpe Ratio) which corrects for selection bias in large trial populations.
The **GT-Score (Golden Ticket Score)** is a composite objective fitness function designed to embed anti-overfitting principles directly into a strategy's optimization phase, replacing the standard Sharpe Ratio [1]. The exact mathematical formulation is **$\text{GT-Score} = \frac{\mu \cdot \ln(z) \cdot R^2}{\sigma_d}$** [1].

This formula balances performance, statistical validity, and risk by breaking down into four distinct mathematical components:
*   **$\mu$ (Mean Return):** This variable actively rewards the base performance and overall profitability of the trading strategy [2].
*   **$\ln(z)$ (Significance Gatekeeper):** Representing the natural logarithm of a statistical Z-score, this component acts as a mathematical gatekeeper to ensure that the generated returns are genuinely statistically significant rather than the result of random chance [2].
*   **$R^2$ (Consistency):** This is the R-squared value of the strategy's equity curve [2]. It heavily penalizes erratic, jagged profit paths, ensuring the algorithm is punished if it relies on a few lucky, outlier trades to generate its returns [2].
*   **$\sigma_d$ (Downside Deviation):** By dividing the numerator by the downside deviation, the formula penalizes only negative volatility, acting similarly to a Sortino ratio [2]. This actively punishes strategies that suffer deep drawdowns when trade sequences turn against them, prioritizing capital preservation [2].

**The Role of GT-Score vs. DSR**
Within the framework's evaluation architecture, these two metrics serve distinct, sequential roles: the **GT-Score acts as the active optimizer** during the search, while the **Deflated Sharpe Ratio (DSR) acts as the post-optimization gatekeeper** [3]. 

Because autonomous AI agents test millions of strategy permutations to maximize the GT-Score, they are mathematically guaranteed to generate false positivesâ€”strategies that appear highly profitable purely due to statistical chance [3, 4]. This creates massive selection bias, also known as the Multiple Testing Penalty [4]. 

The **DSR strictly corrects for this selection bias in large trial populations** [4]. Instead of requiring a standard Sharpe Ratio, the DSR calculates a dynamically elevated hurdle rate analytically using the False Strategy Theorem [4]. This elevated threshold accounts for the total number of independent trials ($N$), the variance of the Sharpe ratios across all failed trials, and the non-normality of the returns (such as skewness and kurtosis) [4-6]. 

Ultimately, if a strategy successfully maximizes its GT-Score during the backtest but fails to clear the mathematically elevated DSR hurdle afterward, the system automatically rejects the strategy as a curve-fitted statistical fluke [6, 7].

### Q: Explain 'Slippage & Impact Modeling', particularly the 'Square Root Impact Law' and 'Liquidity Adjusted Slippage'. Furthermore, define 'Monte Carlo Robustness' through 1000-iteration shuffle testing and Bootstrap confidence (Conf_seq) used for eliminating sequence risk.
**Slippage & Impact Modeling**
Standard backtests often generate "optimistic" fictitious profits by assuming instant fills at the mid-price and ignoring how a trade affects the market [1, 2]. To eradicate this, the framework abandons instantaneous execution and applies **Liquidity-Adjusted Slippage** through dynamic models that scale with an asset's liquidity profile and the requested position size [3, 4].

For aggressive market orders that cross the spread, the system mathematically calculates this friction using the **Square Root Impact Law** [3, 5]. The formula is:
**$$\text{Impact} = \sigma \cdot \pi \cdot \sqrt{\frac{Q}{V}}$$**
This dynamically penalizes the execution price based on four variables:
*   **$Q$:** The requested order size [6].
*   **$V$:** The asset's average daily volume [6].
*   **$\sigma$:** The daily price volatility [6].
*   **$\pi$:** A permanent impact coefficient (e.g., ~0.1 for crypto markets) [6].

By implementing this law, the system mathematically proves that as capital allocation ($Q$) increases, execution friction geometrically increases, eventually defining a **Capacity Horizon** where slippage completely consumes the strategy's theoretical edge [7-9]. The UI visualizes these costs using a **Slippage Heatmap** to flag historical "Liquidity Gaps" where thin liquidity would have caused massive slippage [10, 11].

**Monte Carlo Robustness & Sequence Risk**
To verify that a strategy's success is structurally robust and not just a "lucky sequence" of historical trades, the framework aggressively tests for **Sequence Risk** using bootstrap resampling techniques [12]. 

*   **Monte Carlo Reshuffle (1000-Iteration Shuffle):** The system takes the exact historical trades generated by the strategy and reshuffles their chronological order 1,000 times [13, 14]. Because the exact same trades are used, all 1,000 simulated equity curves arrive at the identical final profit endpoint, but they take wildly divergent paths [13, 14]. This mathematically exposes the strategy's vulnerability to an "unlucky sequence" of consecutive losing trades, frequently revealing a maximum drawdown significantly larger than the original backtest [13, 14].
*   **Monte Carlo Resample (Bootstrapping):** To introduce further variation, the system randomly selects historical trades *with replacement* until reaching the backtest's total trade count [13, 14]. This means the worst losing trades could be selected multiple times in a row, actively stress-testing whether the algorithm's position sizing and risk management can survive a catastrophic sequence of compounded losses [13, 14].

*(Note: While the provided sources do not explicitly use the term "Conf_seq", they detail how the system establishes bootstrap confidence intervals based on these simulations).* 

Using the results of these 1,000+ synthetic simulations, the UI constructs a **Probability Cone** by plotting the **5th and 95th percentile equity bands** [15]. This creates a strict mathematical and visual boundary for expected future performance; if live trading results fall outside of this 95% confidence cone, it signals to the trader that the strategy has broken its expected risk parameters and is actively underperforming [15].