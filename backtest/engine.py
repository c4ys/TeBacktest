"""
Backtest engine for executing trading strategies
"""
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import pandas as pd

from .strategy import Strategy
from .order import Order, OrderSide, OrderType


@dataclass
class Trade:
    """Represents a single trade"""
    entry_time: datetime
    entry_price: float
    exit_time: Optional[datetime] = None
    exit_price: Optional[float] = None
    direction: str = "long"  # 'long' or 'short'
    size: float = 1.0
    pnl: float = 0.0
    pnl_pct: float = 0.0
    entry_reason: Optional[str] = None
    exit_reason: Optional[str] = None

    def close(self, exit_time: datetime, exit_price: float, reason: Optional[str] = None):
        """Close the trade"""
        self.exit_time = exit_time
        self.exit_price = exit_price
        self.exit_reason = reason

        if self.direction == "long":
            self.pnl = (exit_price - self.entry_price) * self.size
            self.pnl_pct = (exit_price / self.entry_price - 1) * 100
        else:  # short
            self.pnl = (self.entry_price - exit_price) * self.size
            self.pnl_pct = (1 - exit_price / self.entry_price) * 100


class BacktestEngine:
    """Simple backtest engine"""

    def __init__(
        self,
        strategy: Strategy,
        initial_capital: float = 10000.0,
        commission: float = 0.001,  # 0.1%
        position_size: float = 1.0   # Fraction of capital per trade
    ):
        """
        Initialize backtest engine

        Args:
            strategy: Trading strategy to backtest
            initial_capital: Starting capital
            commission: Commission rate per trade
            position_size: Position size as fraction of capital (0-1)
        """
        self.strategy = strategy
        self.initial_capital = initial_capital
        self.commission = commission
        self.position_size = position_size

        # State
        self.capital = initial_capital
        self.position: Optional[Trade] = None
        self.trades: List[Trade] = []
        self.equity_curve: List[float] = []
        self.timestamps: List[datetime] = []

    def run(self, data: pd.DataFrame, verbose: bool = True) -> Dict[str, Any]:
        """
        Run backtest on historical data using incremental updates

        Args:
            data: OHLCV data
            verbose: Print progress

        Returns:
            Backtest results dictionary
        """
        if verbose:
            print(f"\n{'='*60}")
            print(f"Running backtest: {self.strategy.name}")
            print(f"{'='*60}")
            print(f"Initial capital: ${self.initial_capital:,.2f}")
            print(f"Data period: {data.index[0]} to {data.index[-1]}")
            print(f"Total bars: {len(data)}")
            print(f"{'='*60}\n")

        # Initialize strategy (creates indicators without pre-filling)
        self.strategy.init(data)

        # Iterate through each bar incrementally
        for i, (timestamp, row) in enumerate(data.iterrows()):
            # Convert pandas Timestamp to datetime
            ts: datetime = pd.Timestamp(timestamp).to_pydatetime()  # type: ignore

            # Strategy.next() will incrementally update indicators and generate order
            order = self.strategy.next(i, row)

            # Execute order if generated
            if order is not None:
                self._execute_order(order, ts, float(row["close"]))

            # Update equity curve
            equity = self._calculate_equity(row["close"])
            self.equity_curve.append(equity)
            self.timestamps.append(ts)

            # Print progress
            if verbose and (i + 1) % 1000 == 0:
                print(f"Processed {i + 1}/{len(data)} bars... "
                      f"Equity: ${equity:,.2f}")

        # Close any open position at the end
        if self.position is not None:
            last_row = data.iloc[-1]
            self._close_position(data.index[-1], last_row["close"])

        if verbose:
            print(f"\nBacktest complete!")
            print(f"{'='*60}\n")

        return self._generate_results()

    def _execute_order(self, order: Order, timestamp: datetime, current_price: float):
        """
        Execute an order

        Args:
            order: Order to execute
            timestamp: Current timestamp
            current_price: Current market price
        """
        # For now, only handle market orders
        if order.order_type != OrderType.MARKET:
            return

        if order.side == OrderSide.BUY:
            # Buy signal - open position if no position exists
            if self.position is None:
                self._open_long(timestamp, current_price, order.size, order.reason)
        elif order.side == OrderSide.SELL:
            # Sell signal - close position if position exists
            if self.position is not None:
                self._close_position(timestamp, current_price, order.reason)

    def _open_long(self, timestamp: datetime, price: float, size_fraction: float = 1.0, reason: Optional[str] = None):
        """Open a long position"""
        # Calculate position size
        trade_value = self.capital * self.position_size * size_fraction
        commission_cost = trade_value * self.commission
        size = (trade_value - commission_cost) / price

        self.position = Trade(
            entry_time=timestamp,
            entry_price=price,
            direction="long",
            size=size,
            entry_reason=reason
        )

        self.capital -= commission_cost

    def _close_position(self, timestamp: datetime, price: float, reason: Optional[str] = None):
        """Close current position"""
        if self.position is None:
            return

        # Close the trade
        self.position.close(timestamp, price, reason)

        # Calculate proceeds
        proceeds = self.position.size * price
        commission_cost = proceeds * self.commission
        net_proceeds = proceeds - commission_cost

        # Update capital
        trade_value = self.position.size * self.position.entry_price
        self.capital += net_proceeds - trade_value

        # Record trade
        self.trades.append(self.position)
        self.position = None

    def _calculate_equity(self, current_price: float) -> float:
        """Calculate current equity"""
        equity = self.capital

        if self.position is not None:
            # Add unrealized PnL
            position_value = self.position.size * current_price
            cost_basis = self.position.size * self.position.entry_price
            equity += (position_value - cost_basis)

        return equity

    def _generate_results(self) -> Dict[str, Any]:
        """Generate backtest results"""
        final_equity = self.equity_curve[-1] if self.equity_curve else self.initial_capital

        return {
            "initial_capital": self.initial_capital,
            "final_equity": final_equity,
            "total_return": (final_equity / self.initial_capital - 1) * 100,
            "total_trades": len(self.trades),
            "trades": self.trades,
            "equity_curve": self.equity_curve,
            "timestamps": self.timestamps
        }
