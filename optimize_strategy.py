"""
Script to run parameter optimization for a given strategy using Bayesian Optimization.
"""
import pandas as pd
import numpy as np
from skopt import gp_minimize
from skopt.space import Integer
from skopt.utils import use_named_args
import warnings

from backtest import DataLoader, BacktestEngine, PerformanceMetrics
from strategies.ma_crossover import EMACrossoverStrategy

# Suppress specific pandas warnings
warnings.filterwarnings("ignore", category=RuntimeWarning, module='numpy')

# Global variables for optimization
loader = DataLoader(data_dir="data/raw")
data = loader.load_data(
    symbol="BTCUSDT",
    interval="30m",
    start_date="2022-09-01",
    end_date="2025-08-31"
)
ohlcv = loader.prepare_ohlcv(data)

# Define the search space for parameters
space = [
    Integer(20, 300, name='fast_period'),
    Integer(50, 600, name='slow_period')
]

# This decorator allows us to pass arguments by name to the objective function
@use_named_args(space)
def objective(fast_period: int, slow_period: int) -> float:
    """
    Objective function for Bayesian optimization.
    We want to maximize Sharpe Ratio, so we return its negative.
    """
    # Ensure fast_period is less than slow_period
    if fast_period >= slow_period:
        return 10.0  # Return a large value to penalize this combination

    print(f"  Testing params: fast={fast_period}, slow={slow_period}...")

    # Create strategy instance
    strategy = EMACrossoverStrategy(fast_period=fast_period, slow_period=slow_period)

    # Run backtest
    engine = BacktestEngine(
        strategy=strategy,
        initial_capital=1000000.0,
        commission=0.001,
        position_size=0.95
    )
    results = engine.run(ohlcv, verbose=False)

    # Calculate metrics
    if results["trades"]:
        metrics = PerformanceMetrics.calculate(results)
        # We want to maximize sharpe ratio, so we minimize its negative
        sharpe = metrics.get("sharpe_ratio", 0)
        return -sharpe if np.isfinite(sharpe) else 10.0
    else:
        # No trades, return a high value to indicate a poor result
        return 10.0

def run_optimization():
    """
    Run optimization for EMACrossoverStrategy to find the best parameters
    using Bayesian Optimization.
    """
    print("="*60)
    print("Running Bayesian Optimization for EMACrossoverStrategy")
    print("="*60)

    print(f"Data loaded: {len(ohlcv)} rows from {ohlcv.index[0]} to {ohlcv.index[-1]}")
    print("\nParameter search space:")
    print(f"  fast_period: {space[0].low} to {space[0].high}")
    print(f"  slow_period: {space[1].low} to {space[1].high}")

    print("\nStarting optimization (50 iterations)...")
    
    result = gp_minimize(
        func=objective,
        dimensions=space,
        n_calls=50,  # Number of iterations
        random_state=42,
        n_jobs=-1    # Use all available CPU cores
    )

    best_params_list = result.x
    best_sharpe = -result.fun

    best_params = {
        'fast_period': best_params_list[0],
        'slow_period': best_params_list[1]
    }

    print("\n" + "="*60)
    print("Optimization Complete!")
    print("="*60)

    if best_sharpe > 0:
        print("\nBest Parameters Found:")
        print(f"  Fast Period: {best_params['fast_period']}")
        print(f"  Slow Period: {best_params['slow_period']}")
        print(f"\n  Best Sharpe Ratio: {best_sharpe:.4f}")

        print("\nRunning final backtest with best parameters...")
        # Run final backtest with best params to get full metrics
        strategy = EMACrossoverStrategy(
            fast_period=best_params['fast_period'],
            slow_period=best_params['slow_period']
        )
        engine = BacktestEngine(
            strategy=strategy,
            initial_capital=1000000.0,
            commission=0.001,
            position_size=0.95
        )
        final_results = engine.run(ohlcv, verbose=True)
        final_metrics = PerformanceMetrics.calculate(final_results)

        print("\nPerformance for Best Parameters:")
        PerformanceMetrics.print_summary(final_metrics)
    else:
        print("\nNo profitable strategy found in the given parameter space and iterations.")


if __name__ == "__main__":
    run_optimization()

