"""
Sample Data Ingestion Pipeline
Demonstrates how to connect to data sources and prepare data for forecasting
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from loguru import logger

# Configure logger
logger.add("logs/data_ingestion.log", rotation="10 MB")


class SalesDataIngestion:
    """
    Sales data ingestion pipeline
    
    In production, this would connect to:
    - ERP systems (SAP, Oracle, etc.)
    - POS systems
    - E-commerce platforms
    - Data warehouses
    """
    
    def __init__(self, output_dir: str = "data/raw"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Initialized SalesDataIngestion with output dir: {self.output_dir}")
    
    def generate_sample_sales_data(
        self,
        start_date: str = "2022-01-01",
        end_date: str = "2024-12-31",
        n_skus: int = 10,
        n_stores: int = 5
    ) -> pd.DataFrame:
        """
        Generate realistic sample sales data
        
        In production, replace this with actual data extraction from:
        - ERP API calls
        - Database queries
        - File imports (CSV, Parquet, etc.)
        """
        logger.info(f"Generating sample sales data from {start_date} to {end_date}")
        logger.info(f"SKUs: {n_skus}, Stores: {n_stores}")
        
        # Date range
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        # Generate data for each SKU-Store combination
        records = []
        
        for sku_idx in range(n_skus):
            for store_idx in range(n_stores):
                sku_id = f"SKU-{sku_idx+1:04d}"
                store_id = f"STORE-{store_idx+1:03d}"
                
                # Base demand varies by SKU
                base_demand = np.random.uniform(50, 200)
                
                # Generate sales with realistic patterns
                for date in dates:
                    # Trend (gradual increase over time)
                    days_since_start = (date - dates[0]).days
                    trend = base_demand * (1 + 0.0001 * days_since_start)
                    
                    # Yearly seasonality
                    day_of_year = date.dayofyear
                    yearly_season = 0.3 * np.sin(2 * np.pi * day_of_year / 365)
                    
                    # Weekly pattern (higher on weekends)
                    day_of_week = date.dayofweek
                    weekly_pattern = 0.2 if day_of_week >= 5 else 0
                    
                    # Holiday boost (simplified)
                    is_holiday = date.month == 12 and date.day >= 20
                    holiday_boost = 0.5 if is_holiday else 0
                    
                    # Random noise
                    noise = np.random.normal(0, 0.1)
                    
                    # Calculate sales
                    sales = trend * (1 + yearly_season + weekly_pattern + holiday_boost + noise)
                    sales = max(0, sales)  # No negative sales
                    
                    # Price (with occasional promotions)
                    base_price = np.random.uniform(10, 50)
                    is_promotion = np.random.random() < 0.1
                    price = base_price * 0.8 if is_promotion else base_price
                    
                    # Record
                    records.append({
                        'date': date,
                        'sku_id': sku_id,
                        'store_id': store_id,
                        'sales_quantity': round(sales, 2),
                        'sales_revenue': round(sales * price, 2),
                        'unit_price': round(price, 2),
                        'is_promotion': is_promotion,
                        'day_of_week': day_of_week,
                        'is_weekend': day_of_week >= 5,
                        'is_holiday': is_holiday
                    })
        
        df = pd.DataFrame(records)
        logger.info(f"Generated {len(df):,} sales records")
        
        return df
    
    def add_external_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Add external features (weather, events, etc.)
        
        In production, this would fetch from:
        - Weather APIs
        - Holiday calendars
        - Event databases
        - Economic indicators
        """
        logger.info("Adding external features...")
        
        # Weather (simulated)
        df['temperature'] = 15 + 10 * np.sin(2 * np.pi * df['date'].dt.dayofyear / 365) + np.random.normal(0, 3, len(df))
        df['precipitation'] = np.random.exponential(2, len(df))
        
        # Marketing spend (simulated)
        df['marketing_spend'] = np.where(
            df['is_promotion'],
            np.random.uniform(100, 500, len(df)),
            np.random.uniform(0, 50, len(df))
        )
        
        logger.info("External features added")
        return df
    
    def save_data(self, df: pd.DataFrame, filename: str = "sales_data.csv"):
        """Save data to file"""
        filepath = self.output_dir / filename
        df.to_csv(filepath, index=False)
        logger.info(f"Data saved to {filepath}")
        logger.info(f"File size: {filepath.stat().st_size / 1024 / 1024:.2f} MB")
        
        return filepath
    
    def get_data_summary(self, df: pd.DataFrame) -> Dict:
        """Get summary statistics"""
        summary = {
            'total_records': len(df),
            'date_range': f"{df['date'].min()} to {df['date'].max()}",
            'n_skus': df['sku_id'].nunique(),
            'n_stores': df['store_id'].nunique(),
            'total_revenue': df['sales_revenue'].sum(),
            'avg_daily_sales': df.groupby('date')['sales_quantity'].sum().mean(),
            'promotion_rate': df['is_promotion'].mean()
        }
        
        logger.info("Data Summary:")
        for key, value in summary.items():
            logger.info(f"  {key}: {value}")
        
        return summary


def main():
    """Run data ingestion pipeline"""
    logger.info("="*60)
    logger.info("SALES DATA INGESTION PIPELINE")
    logger.info("="*60)
    
    # Initialize ingestion
    ingestion = SalesDataIngestion()
    
    # Generate sample data
    df = ingestion.generate_sample_sales_data(
        start_date="2022-01-01",
        end_date="2024-12-31",
        n_skus=20,
        n_stores=10
    )
    
    # Add external features
    df = ingestion.add_external_features(df)
    
    # Save data
    filepath = ingestion.save_data(df, "sales_data_sample.csv")
    
    # Get summary
    summary = ingestion.get_data_summary(df)
    
    # Display sample
    print("\n" + "="*60)
    print("SAMPLE DATA (First 10 rows)")
    print("="*60)
    print(df.head(10).to_string())
    
    print("\n" + "="*60)
    print("DATA SUMMARY")
    print("="*60)
    for key, value in summary.items():
        print(f"  • {key}: {value}")
    
    print("\n" + "="*60)
    print("✓ DATA INGESTION COMPLETE")
    print("="*60)
    print(f"\nData saved to: {filepath}")
    print("\nNext Steps:")
    print("  1. Review the data in data/raw/sales_data_sample.csv")
    print("  2. Run feature engineering: python pipeline/feature_engineering/engineer.py")
    print("  3. Train models: python scripts/train_models.py")
    print()


if __name__ == "__main__":
    main()
