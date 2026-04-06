from sqlalchemy import Column, Integer, String, Float, Boolean, BigInteger, JSON, ForeignKey
from database import Base
import time

class StrategyGenome(Base):
    __tablename__ = "strategy_genomes"
    
    id = Column(Integer, primary_key=True, index=True)
    genome_id = Column(String, unique=True, index=True, nullable=False) # e.g. gen_0_idx_5_timestamp
    expression = Column(String, nullable=False) # The GP tree expression string
    
    # Context
    symbol = Column(String, index=True, nullable=False)
    timeframe = Column(String, index=True, nullable=False)
    created_at = Column(BigInteger, default=lambda: int(time.time() * 1000))
    run_id = Column(String, index=True, nullable=True) # The evolution run that spawned this
    
    # Evolution Metrics
    generation = Column(Integer, nullable=False)
    fitness = Column(Float, nullable=False) # GT-Score
    
    # Backtest Metrics
    sharpe = Column(Float, nullable=False)
    total_return = Column(Float, nullable=False)
    max_drawdown = Column(Float, nullable=False)
    win_rate = Column(Float, nullable=False)
    
    # DSR and Status
    dsr_passed = Column(Boolean, default=False)
    status = Column(String, default="candidate") # candidate, validated, promoted, retired
    
    # Lineage (comma-separated genome_ids of parents, or None if random seed)
    parent_ids = Column(String, nullable=True)
    
    # P3 Sandbox Lineage Tracking
    git_hash = Column(String, nullable=True)     # The exact Git SHA representing this strategy in the sandbox
    hypothesis = Column(String, nullable=True)   # GP's LLM explanation of why this mutation was chosen
    
    # Metadata for the UI to know what rules were used
    config_snapshot = Column(JSON, nullable=True)
    
class EvolutionRun(Base):
    __tablename__ = "evolution_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, unique=True, index=True, nullable=False)
    symbol = Column(String, index=True, nullable=False)
    timeframe = Column(String, index=True, nullable=False)
    
    population_size = Column(Integer, nullable=False)
    generations_target = Column(Integer, nullable=False)
    generations_completed = Column(Integer, default=0)
    
    best_fitness = Column(Float, default=0.0)
    status = Column(String, default="running") # running, completed, failed
    started_at = Column(BigInteger, default=lambda: int(time.time() * 1000))
    completed_at = Column(BigInteger, nullable=True)
    
    config = Column(JSON, nullable=False) # Stores GP configuration parameters

class GenerationLog(Base):
    __tablename__ = "generation_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, index=True, nullable=False)
    generation = Column(Integer, nullable=False)
    
    best_fitness = Column(Float, nullable=False)
    avg_fitness = Column(Float, nullable=False)
    worst_fitness = Column(Float, nullable=False)
    
    diversity_score = Column(Float, nullable=True) # Optional metric
    population_snapshot = Column(JSON, nullable=True) # Array of top N genomes for this generation
    timestamp = Column(BigInteger, default=lambda: int(time.time() * 1000))

class StrategyTrialLog(Base):
    """Stores every single trial for DSR calculation. Even failed ones."""
    __tablename__ = "strategy_trial_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, index=True, nullable=False)
    genome_id = Column(String, index=True, nullable=False)
    
    trial_type = Column(String, nullable=False) # e.g. "evolution", "mutation", "random"
    sharpe = Column(Float, nullable=False)
    total_return = Column(Float, nullable=False)
    is_winner = Column(Boolean, default=False)
    timestamp = Column(BigInteger, default=lambda: int(time.time() * 1000))
