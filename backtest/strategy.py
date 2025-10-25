"""
Strategy base class for backtesting
"""
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import pandas as pd
from .order import Order


class Strategy(ABC):
    """Base class for trading strategies"""

    def __init__(self, name: str = "Strategy"):
        """
        Initialize strategy

        Args:
            name: Strategy name
        """
        self.name = name
        self.indicators = {}

    @abstractmethod
    def init(self, data: pd.DataFrame):
        """
        Initialize strategy with historical data
        Called once before backtest starts

        Args:
            data: Historical OHLCV data
        """
        pass

    @abstractmethod
    def next(self, index: int, row: pd.Series) -> Optional[Order]:
        """
        Generate trading order for current bar

        Args:
            index: Current bar index
            row: Current bar data (OHLCV)

        Returns:
            Order object or None if no action should be taken
        """
        pass

    def get_indicator_values(self) -> Dict[str, Any]:
        """
        Get current indicator values for logging

        Returns:
            Dictionary of indicator names and values
        """
        return {}
