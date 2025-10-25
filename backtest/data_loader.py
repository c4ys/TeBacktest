"""
Data loader for Binance klines data
"""
from pathlib import Path
from typing import Optional
import pandas as pd
import requests
from datetime import datetime
import zipfile
import io


class DataLoader:
    """Load, download, and process Binance klines data"""

    # Binance klines column names
    COLUMNS = [
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_volume",
        "trades",
        "taker_buy_base",
        "taker_buy_quote",
        "ignore"
    ]

    BINANCE_VISION_URL = "https://data.binance.vision/data/spot/monthly/klines"

    def __init__(self, data_dir: str = "data/raw"):
        """
        Initialize data loader

        Args:
            data_dir: Directory containing CSV files
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def download_binance_klines(
        self,
        symbol: str = "BTCUSDT",
        interval: str = "30m",
        start_year_month: str = "2022-09",
        end_year_month: str = "2025-09"
    ):
        """
        Download monthly klines data from Binance Vision

        Args:
            symbol: Trading pair symbol
            interval: Kline interval (e.g., '30m', '1h', '1d')
            start_year_month: Start month in format 'YYYY-MM'
            end_year_month: End month in format 'YYYY-MM'
        """
        # Generate list of year-months
        start = datetime.strptime(start_year_month, "%Y-%m")
        end = datetime.strptime(end_year_month, "%Y-%m")

        current = start
        months = []
        while current <= end:
            months.append(current.strftime("%Y-%m"))
            # Move to next month
            if current.month == 12:
                current = current.replace(year=current.year + 1, month=1)
            else:
                current = current.replace(month=current.month + 1)

        print(f"Downloading {len(months)} months of {symbol} {interval} data...")

        for month in months:
            # Check if CSV file already exists
            csv_filename = f"{symbol}-{interval}-{month}.csv"
            csv_path = self.data_dir / csv_filename
            
            if csv_path.exists():
                print(f"✓ {csv_filename} already exists, skipping")
                continue

            filename = f"{symbol}-{interval}-{month}.zip"
            url = f"{self.BINANCE_VISION_URL}/{symbol}/{interval}/{filename}"

            try:
                print(f"Downloading {filename}...", end=" ")
                response = requests.get(url, timeout=60)

                if response.status_code == 200:
                    # Extract zip file
                    with zipfile.ZipFile(io.BytesIO(response.content)) as zip_ref:
                        # Extract CSV file
                        zip_ref.extract(csv_filename, self.data_dir)
                    print("✓")
                elif response.status_code == 404:
                    print("✗ (not available)")
                else:
                    print(f"✗ (HTTP {response.status_code})")

            except Exception as e:
                print(f"✗ Error: {e}")

        print("\nDownload complete!")
        print(f"Data saved to: {self.data_dir.absolute()}")

    def _normalize_timestamp(self, x: int) -> float:
        """
        Normalize timestamp to milliseconds.
        
        Args:
            x: Timestamp in either milliseconds (13 digits) or microseconds (16 digits)
            
        Returns:
            Timestamp in milliseconds
        """
        return x / 1000 if x > 9999999999999 else x

    def merge_data(
        self,
        symbol: str = "BTCUSDT",
        interval: str = "30m",
        output_file: Optional[str] = None
    ) -> str:
        """
        Merge multiple CSV files into a single file with consistent date format.

        Args:
            symbol: Trading pair symbol
            interval: Kline interval
            output_file: Output file path, defaults to "{symbol}-{interval}-merged.csv"

        Returns:
            Path to the merged file
        """
        # Find all CSV files for the symbol and interval
        pattern = f"{symbol}-{interval}-*.csv"
        csv_files = sorted(self.data_dir.glob(pattern))

        # Filter out merged files
        csv_files = [f for f in csv_files if "-merged.csv" not in f.name]

        if not csv_files:
            raise FileNotFoundError(
                f"No data files found matching pattern: {pattern}"
            )

        print(f"Merging {len(csv_files)} files...")

        # Load and concatenate all CSV files
        dfs = []
        for csv_file in csv_files:
            df = pd.read_csv(csv_file, names=self.COLUMNS)
            dfs.append(df)

        # Combine all dataframes
        merged_df = pd.concat(dfs, ignore_index=True)

        # Normalize timestamps to milliseconds
        merged_df["open_time"] = merged_df["open_time"].astype(float).apply(self._normalize_timestamp)
        
        # Convert to datetime for consistent formatting
        merged_df["timestamp"] = pd.to_datetime(merged_df["open_time"], unit="ms")

        # Convert price and volume columns to float
        price_cols = ["open", "high", "low", "close"]
        volume_cols = ["volume", "quote_volume"]

        for col in price_cols + volume_cols:
            merged_df[col] = pd.to_numeric(merged_df[col], errors="coerce")

        # Sort by timestamp and remove duplicates
        merged_df = merged_df.sort_values("timestamp").drop_duplicates(subset=["timestamp"])

        # Reorder columns: put timestamp first for easier reading
        cols = ["timestamp"] + self.COLUMNS
        merged_df = merged_df[cols]

        # Set default output file name
        if output_file is None:
            output_path = self.data_dir / f"{symbol}-{interval}-merged.csv"
        else:
            output_path = self.data_dir / output_file

        # Save to file without index, including header
        merged_df.to_csv(output_path, index=False)

        print(f"✓ Merged {len(merged_df)} candles")
        print(f"✓ Date range: {merged_df['timestamp'].min()} to {merged_df['timestamp'].max()}")
        print(f"✓ Saved to: {output_path.absolute()}")

        return str(output_path)

    def load_data(
        self,
        symbol: str = "BTCUSDT",
        interval: str = "30m",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Load klines data from CSV files

        Args:
            symbol: Trading pair symbol
            interval: Kline interval
            start_date: Start date (format: 'YYYY-MM-DD'), optional
            end_date: End date (format: 'YYYY-MM-DD'), optional

        Returns:
            DataFrame with OHLCV data
        """
        # Find all CSV files for the symbol and interval
        pattern = f"{symbol}-{interval}-*.csv"
        csv_files = sorted(self.data_dir.glob(pattern))

        # Filter out merged files (load merged file if available)
        merged_files = [f for f in csv_files if "-merged.csv" in f.name]
        if merged_files:
            # Load merged file with header
            df = pd.read_csv(merged_files[0])
            print("Loading merged file...")
        else:
            # Load individual monthly files
            csv_files = [f for f in csv_files if "-merged.csv" not in f.name]
            print(f"Loading {len(csv_files)} files...")
            
            if not csv_files:
                raise FileNotFoundError(
                    f"No data files found matching pattern: {pattern}"
                )

            # Load and concatenate all CSV files (no header)
            dfs = []
            for csv_file in csv_files:
                df_tmp = pd.read_csv(csv_file, names=self.COLUMNS)
                dfs.append(df_tmp)

            # Combine all dataframes
            df = pd.concat(dfs, ignore_index=True)

        # Process timestamp
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"])
        else:
            # Convert open_time to numeric if it's string
            if df["open_time"].dtype == "object":
                df["open_time"] = pd.to_numeric(df["open_time"], errors="coerce")
            
            # Normalize timestamps to milliseconds
            df["open_time"] = df["open_time"].apply(self._normalize_timestamp)
            df["timestamp"] = pd.to_datetime(df["open_time"], unit="ms")

        # Convert price and volume columns to float
        price_cols = ["open", "high", "low", "close"]
        volume_cols = ["volume", "quote_volume"]

        for col in price_cols + volume_cols:
            df[col] = pd.to_numeric(df[col], errors="coerce")

        # Set timestamp as index
        df.set_index("timestamp", inplace=True)

        # Filter by date range if specified
        if start_date:
            df = df[df.index >= start_date]
        if end_date:
            df = df[df.index <= end_date]

        # Sort by timestamp
        df.sort_index(inplace=True)

        print(f"Loaded {len(df)} candles from {df.index[0]} to {df.index[-1]}")

        return df

    def prepare_ohlcv(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract OHLCV data

        Args:
            df: Raw klines dataframe

        Returns:
            DataFrame with only OHLCV columns
        """
        return df[["open", "high", "low", "close", "volume"]].copy()
