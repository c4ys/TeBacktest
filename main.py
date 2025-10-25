"""
Main entry point for backtesting
"""
import argparse
import importlib.util
import sys
from pathlib import Path
import time

from backtest import DataLoader, BacktestEngine, PerformanceMetrics
from backtest.strategy import Strategy


def get_strategy_class_from_file(file_path: str):
    """Dynamically import and get the strategy class from a file."""
    try:
        # Create a module name from the file path
        module_name = Path(file_path).stem
        
        # Create a module spec from the file path
        spec = importlib.util.spec_from_file_location(module_name, file_path)
        if spec is None:
            raise ImportError(f"Could not create module spec from file: {file_path}")
        
        if spec.loader is None:
            raise ImportError(f"No loader found for module spec: {file_path}")

        # Create a new module based on the spec
        module = importlib.util.module_from_spec(spec)
        
        # Add the module to sys.modules to make it available for imports
        # This is important if the strategy file has relative imports
        sys.modules[module_name] = module
        
        # Execute the module in its own namespace
        spec.loader.exec_module(module)

        # Find the first class in the module that inherits from Strategy
        for name in dir(module):
            obj = getattr(module, name)
            if (isinstance(obj, type) and
                issubclass(obj, Strategy) and
                obj is not Strategy):
                return obj
        
        raise AttributeError(f"No Strategy subclass found in module at '{file_path}'")
    except Exception as e:
        raise ImportError(f"Could not import strategy from file '{file_path}'. Error: {e}")


def get_strategy(file_path: str):
    """Factory function to get strategy instance from a file."""
    strategy_class = get_strategy_class_from_file(file_path)
    
    # Here you can add specific parameters if needed, based on class name
    # For now, we'll just instantiate with default parameters.
    return strategy_class()


def main():
    """Run backtest example"""
    total_start_time = time.time()

    parser = argparse.ArgumentParser(description="TeBacktest - A simple backtesting framework.")
    parser.add_argument(
        "strategy_file",
        type=str,
        help="Path to the Python file containing the strategy to backtest."
    )
    args = parser.parse_args()

    strategy_name = Path(args.strategy_file).stem
    print("\n" + "="*60)
    print(f"TeBacktest - Running for strategy: {strategy_name}")
    print(f"File: {args.strategy_file}")
    print("="*60)

    # 1. Load data
    step_start_time = time.time()
    print("\n[1/4] Loading data...")
    loader = DataLoader(data_dir="data/raw")

    # Load BTCUSDT 30m data
    data = loader.load_data(
        symbol="BTCUSDT",
        interval="30m",
        start_date="2022-09-01",
        end_date="2025-08-31"
    )

    # Prepare OHLCV data
    ohlcv = loader.prepare_ohlcv(data)
    print(f"-> Data loading took: {time.time() - step_start_time:.2f}s")

    # 2. Create strategy
    step_start_time = time.time()
    print(f"\n[2/4] Initializing strategy from {args.strategy_file}...")
    strategy = get_strategy(args.strategy_file)
    print(f"-> Strategy initialization took: {time.time() - step_start_time:.2f}s")

    # 3. Run backtest
    step_start_time = time.time()
    print("\n[3/4] Running backtest...")
    engine = BacktestEngine(
        strategy=strategy,
        initial_capital=10000.0,
        commission=0.001,      # 0.1% commission
        position_size=0.95     # Use 95% of capital per trade
    )
    
    results = engine.run(ohlcv, verbose=True)
    print(f"-> Backtest execution took: {time.time() - step_start_time:.2f}s")

    # 4. Print first 3 trade examples and last 3 trades
    if results["trades"]:
        print("\nFirst 3 and last 3 trades:")
        print("-" * 80)
        print(f"{'Entry Time':<20} {'Entry Price':>12} {'Exit Time':<20} "
              f"{'Exit Price':>12} {'PnL':>12} {'PnL %':>10}")
        print("-" * 80)

        for trade in results["trades"][:3] + results["trades"][-3:]:
            print(
                f"{str(trade.entry_time):<20} "
                f"${trade.entry_price:>11.2f} "
                f"{str(trade.exit_time):<20} "
                f"${trade.exit_price:>11.2f} "
                f"${trade.pnl:>11.2f} "
                f"{trade.pnl_pct:>9.2f}%"
            )
        if len(results["trades"]) > 6:
            print(f"... and {len(results['trades']) - 6} more trades\n")
            
    # 5. Calculate and print metrics
    step_start_time = time.time()
    print("\n[4/4] Calculating performance metrics...")
    metrics = PerformanceMetrics.calculate(results)
    PerformanceMetrics.print_summary(metrics)
    print(f"-> Metrics calculation took: {time.time() - step_start_time:.2f}s")


    total_end_time = time.time()
    print(f"\nTotal execution time: {total_end_time - total_start_time:.2f} seconds")
    print("Backtest completed successfully!")


if __name__ == "__main__":
    main()
