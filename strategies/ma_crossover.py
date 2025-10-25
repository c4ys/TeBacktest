"""
Moving Average Crossover Strategy using talipp
"""
from typing import Any, Optional
import pandas as pd
from talipp.indicators import EMA

from backtest.strategy import Strategy
from backtest.order import Order


class EMACrossoverStrategy(Strategy):
    """
    Exponential Moving Average Crossover Strategy

    Strategy logic:
    - Buy when fast EMA crosses above slow EMA
    - Sell when fast EMA crosses below slow EMA
    """

    def __init__(
        self,
        fast_period: int = 300,
        slow_period: int = 430,
    ):
        """
        Initialize strategy

        Args:
            fast_period: Fast EMA period
            slow_period: Slow EMA period
        """
        super().__init__(name=f"EMA_Crossover_{fast_period}_{slow_period}")

        self.fast_period = fast_period
        self.slow_period = slow_period

        # Indicators (will be initialized in init method)
        self.fast_ma: Optional[EMA] = None
        self.slow_ma: Optional[EMA] = None

        # State
        self.prev_fast = None
        self.prev_slow = None

    def init(self, data: pd.DataFrame):
        """
        Initialize indicators (without pre-filling data)

        Args:
            data: Historical OHLCV data (not used in this implementation)
        """
        # Initialize talipp indicators - they will be updated incrementally
        self.fast_ma = EMA(self.fast_period)
        self.slow_ma = EMA(self.slow_period)

        # State for crossover detection
        self.prev_fast = None
        self.prev_slow = None

    def next(self, index: int, row: pd.Series) -> Optional[Order]:
        """
        Generate trading order using incremental updates

        Args:
            index: Current bar index (not used in incremental mode)
            row: Current bar data

        Returns:
            Order object or None
        """
        # Ensure indicators are initialized
        if self.fast_ma is None or self.slow_ma is None:
            return None

        # Incrementally update indicators with new data point
        close = float(row["close"])
        self.fast_ma.add(close)
        self.slow_ma.add(close)

        # Get current indicator values (last value in the list)
        fast_value = self.fast_ma[-1] if len(self.fast_ma) > 0 else None
        slow_value = self.slow_ma[-1] if len(self.slow_ma) > 0 else None

        # Need enough data for both MAs
        if fast_value is None or slow_value is None:
            return None

        # Need previous values for crossover detection
        if self.prev_fast is None or self.prev_slow is None:
            # Store current values for next iteration
            self.prev_fast = fast_value
            self.prev_slow = slow_value
            return None

        order = None

        # Bullish crossover: fast MA crosses above slow MA
        if self.prev_fast <= self.prev_slow and fast_value > slow_value:
            order = Order.market_buy(
                size=1.0,
                reason=f"Golden cross: Fast EMA({fast_value:.2f}) > Slow EMA({slow_value:.2f})"
            )

        # Bearish crossover: fast MA crosses below slow MA
        elif self.prev_fast >= self.prev_slow and fast_value < slow_value:
            order = Order.market_sell(
                size=1.0,
                reason=f"Death cross: Fast EMA({fast_value:.2f}) < Slow EMA({slow_value:.2f})"
            )

        # Update previous values for next iteration
        self.prev_fast = fast_value
        self.prev_slow = slow_value

        return order

    def get_indicator_values(self) -> dict[str, None] | dict[str, Any | None]:
        """Get current indicator values for logging"""
        if not self.fast_ma or not self.slow_ma:
            return {"fast_ma": None, "slow_ma": None}
        return {
            "fast_ma": self.fast_ma[-1] if len(self.fast_ma) > 0 else None,
            "slow_ma": self.slow_ma[-1] if len(self.slow_ma) > 0 else None,
        }
