"""
Feature Engineering Engine
Transforms raw sales data into enriched features for Feast
"""

import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from loguru import logger

class FeatureEngineer:
    def __init__(self, raw_data_path="data/raw/sales_data_sample.csv"):
        self.raw_data_path = Path(raw_data_path)
        self.output_dir = Path("data/features")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run(self):
        logger.info(f"Loading raw data from {self.raw_data_path}")
        df = pd.read_csv(self.raw_data_path)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values(['sku_id', 'store_id', 'date'])

        logger.info("Generating temporal & lag features...")
        
        # 1. Rolling Features
        for window in [7, 30]:
            df[f'rolling_mean_{window}d'] = df.groupby(['sku_id', 'store_id'])['sales_quantity'].transform(
                lambda x: x.rolling(window=window, min_periods=1).mean()
            )
            df[f'rolling_std_{window}d'] = df.groupby(['sku_id', 'store_id'])['sales_quantity'].transform(
                lambda x: x.rolling(window=window, min_periods=1).std()
            )

        # 2. Lag Features
        for lag in [7, 30]:
            df[f'sales_lag_{lag}d'] = df.groupby(['sku_id', 'store_id'])['sales_quantity'].shift(lag)

        # 3. Feast Requirements (Timestamps)
        df['event_timestamp'] = df['date']
        df['created_timestamp'] = datetime.now()
        
        # Fill NaNs
        df = df.fillna(0)

        # 4. Save to Parquet (Optimized for Feast)
        output_path = self.output_dir / "sales_features.parquet"
        df.to_parquet(output_path, index=False)
        
        logger.success(f"Feature engineering complete. Saved to {output_path}")
        return output_path

if __name__ == "__main__":
    # Ensure sample data exists first
    from pipeline.ingestion.sales_ingestion import main as run_ingestion
    run_ingestion()
    
    engineer = FeatureEngineer()
    engineer.run()
