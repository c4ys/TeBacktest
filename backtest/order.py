"""
Order class for representing trading orders
"""
from dataclasses import dataclass
from typing import Optional, Literal
from enum import Enum


class OrderType(Enum):
    """Order type enumeration"""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"


class OrderSide(Enum):
    """Order side enumeration"""
    BUY = "buy"
    SELL = "sell"


@dataclass
class Order:
    """
    Represents a trading order

    Attributes:
        side: Order side ('buy' or 'sell')
        order_type: Type of order (market, limit, etc.)
        size: Order size as fraction of available capital (0.0 to 1.0)
        limit_price: Limit price for limit orders
        stop_price: Stop price for stop orders
        reason: Reason for placing this order (for logging)
    """
    side: OrderSide
    order_type: OrderType = OrderType.MARKET
    size: float = 1.0  # Fraction of available capital
    limit_price: Optional[float] = None
    stop_price: Optional[float] = None
    reason: Optional[str] = None

    def __post_init__(self):
        """Validate order parameters"""
        if not 0.0 < self.size <= 1.0:
            raise ValueError(f"Order size must be between 0.0 and 1.0, got {self.size}")

        if self.order_type == OrderType.LIMIT and self.limit_price is None:
            raise ValueError("Limit orders require limit_price")

        if self.order_type == OrderType.STOP and self.stop_price is None:
            raise ValueError("Stop orders require stop_price")

        if self.order_type == OrderType.STOP_LIMIT:
            if self.limit_price is None or self.stop_price is None:
                raise ValueError("Stop-limit orders require both limit_price and stop_price")

    @classmethod
    def market_buy(cls, size: float = 1.0, reason: Optional[str] = None) -> "Order":
        """
        Create a market buy order

        Args:
            size: Position size as fraction of capital (default 1.0 = 100%)
            reason: Reason for buying

        Returns:
            Market buy order
        """
        return cls(side=OrderSide.BUY, order_type=OrderType.MARKET, size=size, reason=reason)

    @classmethod
    def market_sell(cls, size: float = 1.0, reason: Optional[str] = None) -> "Order":
        """
        Create a market sell order

        Args:
            size: Position size as fraction to sell (default 1.0 = 100%)
            reason: Reason for selling

        Returns:
            Market sell order
        """
        return cls(side=OrderSide.SELL, order_type=OrderType.MARKET, size=size, reason=reason)

    @classmethod
    def limit_buy(cls, limit_price: float, size: float = 1.0, reason: Optional[str] = None) -> "Order":
        """
        Create a limit buy order

        Args:
            limit_price: Maximum price to buy at
            size: Position size as fraction of capital
            reason: Reason for buying

        Returns:
            Limit buy order
        """
        return cls(
            side=OrderSide.BUY,
            order_type=OrderType.LIMIT,
            size=size,
            limit_price=limit_price,
            reason=reason
        )

    @classmethod
    def limit_sell(cls, limit_price: float, size: float = 1.0, reason: Optional[str] = None) -> "Order":
        """
        Create a limit sell order

        Args:
            limit_price: Minimum price to sell at
            size: Position size as fraction to sell
            reason: Reason for selling

        Returns:
            Limit sell order
        """
        return cls(
            side=OrderSide.SELL,
            order_type=OrderType.LIMIT,
            size=size,
            limit_price=limit_price,
            reason=reason
        )

    def __repr__(self) -> str:
        """String representation of order"""
        parts = [f"{self.side.value.upper()} {self.order_type.value}"]
        parts.append(f"size={self.size:.2%}")

        if self.limit_price is not None:
            parts.append(f"limit=${self.limit_price:.2f}")

        if self.stop_price is not None:
            parts.append(f"stop=${self.stop_price:.2f}")

        if self.reason:
            parts.append(f"({self.reason})")

        return " ".join(parts)
