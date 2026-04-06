import operator
import math
import random
import numpy as np
import pandas as pd
from typing import List, Tuple, Dict, Any

from deap import base, creator, tools, gp
import deap.algorithms as algorithms

# --- Strongly-Typed GP Primitives setup ---
# We use numpy arrays as our basic type for vectorized evaluation
class Array(np.ndarray):
    pass

# We need some protective wrappers for math functions to handle NaNs/Infs
def protected_div(left, right):
    with np.errstate(divide='ignore', invalid='ignore'):
        res = np.where(right == 0, 1.0, left / right)
    return res

def protected_sqrt(x):
    return np.sqrt(np.abs(x))

def protected_log(x):
    with np.errstate(divide='ignore', invalid='ignore'):
        res = np.where(np.abs(x) < 1e-10, 0.0, np.log(np.abs(x)))
    return res

def where_cond(cond, true_val, false_val):
    """If cond > 0, true_val else false_val"""
    return np.where(cond > 0, true_val, false_val)

def cross_over(series1, series2):
    """1 if series1 crosses above series2, else 0"""
    # Shift by 1 to detect crossing
    s1_prev = np.roll(series1, 1)
    s2_prev = np.roll(series2, 1)
    # Avoid first element issues
    s1_prev[0] = series1[0]
    s2_prev[0] = series2[0]
    
    cross_up = (s1_prev <= s2_prev) & (series1 > series2)
    cross_down = (s1_prev >= s2_prev) & (series1 < series2)
    
    res = np.zeros_like(series1)
    res[cross_up] = 1.0
    res[cross_down] = -1.0
    return res

# 1. Initialize DEAP Creator exactly once
if not hasattr(creator, "FitnessMax"):
    creator.create("FitnessMax", base.Fitness, weights=(1.0,))
if not hasattr(creator, "Individual"):
    creator.create("Individual", gp.PrimitiveTree, fitness=creator.FitnessMax, lineage=None)

class GPEngine:
    def __init__(self, data: pd.DataFrame, config: Dict[str, Any] = None):
        """
        Initializes the GP Engine with historical data for vectorized evaluation.
        `data` must contain technical indicators pre-calculated:
        close, returns, RSI_14, ATR_14, MACD, etc.
        """
        self.data = data
        self.config = config or {}
        
        self.pop_size = self.config.get("pop_size", 100)
        self.generations = self.config.get("generations", 20)
        self.cx_prob = self.config.get("cx_prob", 0.5)
        self.mut_prob = self.config.get("mut_prob", 0.2)
        
        # Execution Rules
        self.maker_fee = self.config.get("maker_fee", 0.001)
        self.taker_fee = self.config.get("taker_fee", 0.001)
        self.slippage_bps = self.config.get("slippage_bps", 1.0)
        self.pos_size_pct = self.config.get("position_size_pct", 0.1)
        self.is_oos_ratio = self.config.get("is_oos_ratio", 0.7)
        
        self._setup_pset()
        self._setup_toolbox()
        
    def _setup_pset(self):
        """Define the typed primitive set."""
        # Our tree evaluates floats (it will return an array of floats ultimately)
        self.pset = gp.PrimitiveSetTyped("MAIN", [Array]*10, Array)
        # Arguments: 
        # ARG0=close, ARG1=returns, ARG2=rsi, ARG3=macd, ARG4=macdsignal, ARG5=atr, ARG6=volatility, ARG7=volume, ARG8=frac_diff, ARG9=hurst
        self.pset.renameArguments(ARG0='close')
        self.pset.renameArguments(ARG1='returns')
        self.pset.renameArguments(ARG2='rsi')
        self.pset.renameArguments(ARG3='macd')
        self.pset.renameArguments(ARG4='macdsignal')
        self.pset.renameArguments(ARG5='atr')
        self.pset.renameArguments(ARG6='vol')
        self.pset.renameArguments(ARG7='volume')
        self.pset.renameArguments(ARG8='frac_diff')
        self.pset.renameArguments(ARG9='hurst')

        # Arithmetic
        self.pset.addPrimitive(np.add, [Array, Array], Array, name="add")
        self.pset.addPrimitive(np.subtract, [Array, Array], Array, name="sub")
        self.pset.addPrimitive(np.multiply, [Array, Array], Array, name="mul")
        self.pset.addPrimitive(protected_div, [Array, Array], Array, name="div")
        
        # Logic / Conditionals
        self.pset.addPrimitive(where_cond, [Array, Array, Array], Array, name="where")
        self.pset.addPrimitive(cross_over, [Array, Array], Array, name="cross")
        
        # Ephemeral constant (single float projected to array isn't fully typed right in DEAP
        # without a broadcast function, so we'll just add random constants.
        # But for STGP with Arrays, standard constants are tricky unless we create an array of constants.
        # So we skip constants for now to prevent broadcasting issues, or we use a broadcast primitive.
        def constant_array(val):
            return np.full(len(self.data), val, dtype=float)
            
        def make_rand_const():
            return constant_array(random.uniform(-1.0, 1.0))
            
        # Add some fixed constant arrays
        self.pset.addTerminal(constant_array(0.0), Array, name="Zero")
        self.pset.addTerminal(constant_array(1.0), Array, name="One")
        self.pset.addTerminal(constant_array(-1.0), Array, name="MinusOne")

    def _setup_toolbox(self):
        self.toolbox = base.Toolbox()
        self.toolbox.register("expr", gp.genHalfAndHalf, pset=self.pset, min_=1, max_=3)
        self.toolbox.register("individual", tools.initIterate, creator.Individual, self.toolbox.expr)
        self.toolbox.register("population", tools.initRepeat, list, self.toolbox.individual)
        self.toolbox.register("compile", gp.compile, pset=self.pset)

        self.toolbox.register("evaluate", self._evaluate_individual)
        self.toolbox.register("select", tools.selTournament, tournsize=3)
        self.toolbox.register("mate", gp.cxOnePoint)
        self.toolbox.register("expr_mut", gp.genFull, min_=0, max_=2)
        self.toolbox.register("mutate", gp.mutUniform, expr=self.toolbox.expr_mut, pset=self.pset)

        self.toolbox.decorate("mate", gp.staticLimit(key=operator.attrgetter("height"), max_value=8))
        self.toolbox.decorate("mutate", gp.staticLimit(key=operator.attrgetter("height"), max_value=8))

    def _evaluate_individual(self, individual):
        """Vectorized evaluation of a GP tree on historical data to yield GT-Score."""
        from .fitness import gt_score
        
        # Compile tree
        try:
            func = self.toolbox.compile(expr=individual)
            # Evaluate over entire historical dataset at once
            signal_arr = func(
                self.data['close'].values,
                self.data['returns'].values,
                self.data['rsi'].values,
                self.data['macd'].values,
                self.data['macdsignal'].values,
                self.data['atr'].values,
                self.data['volatility'].values,
                self.data['volume'].values,
                self.data['frac_diff'].values,
                self.data['hurst'].values
            )
            
            # Map rule: > 0.1 is LONG, < -0.1 is SHORT, else FLAT
            positions = np.zeros_like(signal_arr, dtype=int)
            positions = np.where(signal_arr > 0.1, 1, positions)
            positions = np.where(signal_arr < -0.1, -1, positions)
            
            # Shift positions to avoid lookahead bias. Signal generated on close of bar T, 
            # position entered on open of bar T+1, capturing return of bar T+1
            # ── REALISTIC PHYSICS ──
            # Entries/Exits (trades)
            trades = np.abs(np.diff(positions))
            # Cost per trade = Taker Fee + Slippage fraction
            # Approximation: We apply cost on the position diff
            cost_rate = self.taker_fee + (self.slippage_bps / 10000.0)
            costs = trades * cost_rate
            
            # Strategy returns (shifted alignment)
            # Signal on close of bar T, enter on open of bar T+1, capture return of T+1
            data_returns = self.data['returns'].values
            strat_returns = (positions[:-1] * data_returns[1:])
            # Deduct costs (trades array is length N-1)
            strat_returns = strat_returns - costs
            
            # IS/OOS Split for fitness
            split_idx = int(len(strat_returns) * self.is_oos_ratio)
            insample_returns = strat_returns[:split_idx]
            
            # Equity curve (for IS metrics)
            equity_curve = np.cumprod(1 + insample_returns) * 10000 
            
            # If no trades happened
            if np.sum(np.abs(positions)) < 5:
                return (0.0,)
                
            # Compute GT-Score on In-Sample data
            score = gt_score(insample_returns, equity_curve, tree_depth=individual.height, max_depth=6)
            
            if np.isnan(score) or np.isinf(score):
                return (0.0,)
                
            return (score,)
            
        except Exception as e:
            # Tree failed to evaluate (e.g. math error)
            return (0.0,)

    def run(self, generation_callback=None):
        """Run the GP evolution."""
        pop = self.toolbox.population(n=self.pop_size)
        hof = tools.HallOfFame(10) # Keep best 10
        
        # Evaluate initial population
        invalid_ind = [ind for ind in pop if not ind.fitness.valid]
        fitnesses = map(self.toolbox.evaluate, invalid_ind)
        for ind, fit in zip(invalid_ind, fitnesses):
            ind.fitness.values = fit
            
        if hof is not None:
            hof.update(pop)
            
        # Evolution loop
        for gen in range(1, self.generations + 1):
            # Select the next generation individuals
            offspring = self.toolbox.select(pop, len(pop))
            offspring = list(map(self.toolbox.clone, offspring))
            
            # Apply crossover and mutation
            for child1, child2 in zip(offspring[::2], offspring[1::2]):
                if random.random() < self.cx_prob:
                    self.toolbox.mate(child1, child2)
                    del child1.fitness.values
                    del child2.fitness.values
                    
            for mutant in offspring:
                if random.random() < self.mut_prob:
                    self.toolbox.mutate(mutant)
                    del mutant.fitness.values
                    
            # Evaluate the individuals with an invalid fitness
            invalid_ind = [ind for ind in offspring if not ind.fitness.valid]
            fitnesses = map(self.toolbox.evaluate, invalid_ind)
            for ind, fit in zip(invalid_ind, fitnesses):
                ind.fitness.values = fit
                
            # Update the hall of fame
            if hof is not None:
                hof.update(offspring)
                
            # Replace the current population
            pop[:] = offspring
            
            # Extract basic stats
            fits = [ind.fitness.values[0] for ind in pop]
            best_fit = max(fits)
            avg_fit = sum(fits) / len(fits)
            worst_fit = min(fits)
            
            if generation_callback:
                generation_callback(gen, best_fit, avg_fit, worst_fit)
                
        return pop, hof, None
