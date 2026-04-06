from abc import ABC, abstractmethod
import pandas as pd
from typing import Any
import optuna
from enum import Enum
from dataclasses import dataclass

class Signal(Enum):
    HOLD = 0
    BUY = 1
    SELL = -1

@dataclass
class WFStrategyConfig:
    name: str
    params: dict

class BaseWFStrategy(ABC):
    """
    Abstract base class for Walk-Forward Strategies.
    Requires strategies to define their parameter search space for Optuna.
    """
    def __init__(self, config: WFStrategyConfig):
        self.config = config

    @classmethod
    @abstractmethod
    def define_params(cls, trial: optuna.Trial) -> dict[str, Any]:
        """
        Define the Optuna search space for this strategy's parameters.
        Example: return {"period": trial.suggest_int("period", 5, 50)}
        """
        pass

    @abstractmethod
    def calculate_indicators(self, historical_data: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate indicators globally across the dataset using strictly causal math.
        Constraint: Never use df.iloc[current_index + 1:], filtfilt, or any rolling functions 
        that leak future data backward. Use shift() and causal filters like lfilter.
        """
        pass

    @abstractmethod
    def generate_signal(self, indicators: pd.DataFrame, current_bar_index: int) -> Signal:
        """
        Generate trading signal for the current_bar_index based on computed indicators.
        Must evaluate only indicators.iloc[:current_bar_index+1].
        """
        pass
