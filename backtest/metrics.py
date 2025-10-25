"""
Performance metrics calculator
"""
from typing import List, Dict, Any
import pandas as pd
from .engine import Trade


class PerformanceMetrics:
    """Calculate backtest performance metrics"""

    @staticmethod
    def calculate(results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate performance metrics from backtest results

        Args:
            results: Backtest results dictionary

        Returns:
            Dictionary of performance metrics
        """
        trades = results["trades"]
        equity_curve = results["equity_curve"]
        initial_capital = results["initial_capital"]

        if not trades:
            return {
                "total_trades": 0,
                "winning_trades": 0,
                "losing_trades": 0,
                "win_rate": 0.0,
                "avg_win": 0.0,
                "avg_loss": 0.0,
                "profit_factor": 0.0,
                "max_drawdown": 0.0,
                "sharpe_ratio": 0.0,
                "total_return": results["total_return"]
            }

        # Separate winning and losing trades
        winning_trades = [t for t in trades if t.pnl > 0]
        losing_trades = [t for t in trades if t.pnl < 0]

        # Calculate metrics
        total_trades = len(trades)
        win_count = len(winning_trades)
        loss_count = len(losing_trades)

        win_rate = (win_count / total_trades * 100) if total_trades > 0 else 0

        avg_win = (
            sum(t.pnl for t in winning_trades) / win_count
            if win_count > 0 else 0
        )

        avg_loss = (
            sum(t.pnl for t in losing_trades) / loss_count
            if loss_count > 0 else 0
        )

        total_wins = sum(t.pnl for t in winning_trades)
        total_losses = abs(sum(t.pnl for t in losing_trades))

        profit_factor = (
            total_wins / total_losses
            if total_losses > 0 else float('inf')
        )

        # Calculate max drawdown
        max_drawdown = PerformanceMetrics._calculate_max_drawdown(equity_curve)

        # Calculate Sharpe ratio (annualized, assuming 30m bars)
        sharpe_ratio = PerformanceMetrics._calculate_sharpe_ratio(
            equity_curve, initial_capital
        )

        return {
            "total_trades": total_trades,
            "winning_trades": win_count,
            "losing_trades": loss_count,
            "win_rate": win_rate,
            "avg_win": avg_win,
            "avg_loss": avg_loss,
            "profit_factor": profit_factor,
            "max_drawdown": max_drawdown,
            "sharpe_ratio": sharpe_ratio,
            "total_return": results["total_return"]
        }

    @staticmethod
    def _calculate_max_drawdown(equity_curve: List[float]) -> float:
        """Calculate maximum drawdown percentage"""
        if not equity_curve:
            return 0.0

        equity_series = pd.Series(equity_curve)
        cummax = equity_series.cummax()
        drawdown = (equity_series - cummax) / cummax * 100
        return abs(drawdown.min())

    @staticmethod
    def _calculate_sharpe_ratio(
        equity_curve: List[float],
        initial_capital: float,
        risk_free_rate: float = 0.0
    ) -> float:
        """Calculate annualized Sharpe ratio"""
        if len(equity_curve) < 2:
            return 0.0

        equity_series = pd.Series(equity_curve)
        returns = equity_series.pct_change().dropna()

        if len(returns) == 0 or returns.std() == 0:
            return 0.0

        # Annualize (30m bars = 48 per day, 365 days per year)
        periods_per_year = 48 * 365

        excess_returns = returns - risk_free_rate / periods_per_year
        sharpe = excess_returns.mean() / returns.std()
        sharpe_annualized = sharpe * (periods_per_year ** 0.5)

        return sharpe_annualized

    @staticmethod
    def print_summary(metrics: Dict[str, Any]):
        """Print formatted metrics summary"""
        print("\n" + "="*60)
        print("PERFORMANCE SUMMARY")
        print("="*60)
        print(f"Total Return:        {metrics['total_return']:>10.2f}%")
        print(f"Total Trades:        {metrics['total_trades']:>10}")
        print(f"Winning Trades:      {metrics['winning_trades']:>10}")
        print(f"Losing Trades:       {metrics['losing_trades']:>10}")
        print(f"Win Rate:            {metrics['win_rate']:>10.2f}%")
        print(f"Average Win:         ${metrics['avg_win']:>10.2f}")
        print(f"Average Loss:        ${metrics['avg_loss']:>10.2f}")
        print(f"Profit Factor:       {metrics['profit_factor']:>10.2f}")
        print(f"Max Drawdown:        {metrics['max_drawdown']:>10.2f}%")
        print(f"Sharpe Ratio:        {metrics['sharpe_ratio']:>10.2f}")
        print("="*60 + "\n")
