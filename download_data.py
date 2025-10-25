"""
Download BTCUSDT 30m klines data from Binance Vision
"""
from backtest import DataLoader


def main():
    """Download and optionally merge Binance klines data"""
    print("\n" + "=" * 60)
    print("TeBacktest - Data Download Utility")
    print("=" * 60)

    # Create data loader
    loader = DataLoader(data_dir="data/raw")

    # Download data
    print("\n[1/2] Downloading data...")
    loader.download_binance_klines(
        symbol="BTCUSDT",
        interval="30m",
        start_year_month="2022-09",
        end_year_month="2025-09"
    )

    # Optionally merge data
    print("\n[2/2] Merging data files...")
    loader.merge_data(
        symbol="BTCUSDT",
        interval="30m"
    )

    print("\n" + "=" * 60)
    print("Data download and merge completed successfully!")
    print("=" * 60)


if __name__ == "__main__":
    main()
