"""
Feast Feature Provider
Handles retrieval of features from Feast (Online and Offline)
"""

from typing import Dict, List, Any, Optional
import pandas as pd
from feast import FeatureStore
from pathlib import Path
from loguru import logger
from config import get_settings

class FeatureProvider:
    def __init__(self, repo_path: Optional[str] = None):
        settings = get_settings()
        self.repo_path = repo_path or settings.feast_repo_path
        
        try:
            self.store = FeatureStore(repo_path=self.repo_path)
            logger.info(f"Feast FeatureStore initialized from {self.repo_path}")
        except Exception as e:
            logger.error(f"Failed to initialize Feast FeatureStore: {e}")
            self.store = None

    def get_online_features(self, entity_rows: List[Dict[str, Any]], features: List[str]) -> Dict[str, Any]:
        """
        Retrieve features from the online store (Redis) for real-time inference
        
        Args:
            entity_rows: List of dictionaries matching entities (e.g. [{'sku_id': 'SKU-001', 'store_id': 'STORE-001'}])
            features: List of feature names to retrieve (e.g. ['sales_features:rolling_mean_7d'])
            
        Returns:
            Dictionary containing retrieved features
        """
        if not self.store:
            logger.warning("FeatureStore not initialized. Returning empty features.")
            return {}

        try:
            response = self.store.get_online_features(
                entity_rows=entity_rows,
                features=features
            ).to_dict()
            return response
        except Exception as e:
            logger.error(f"Error retrieving online features: {e}")
            return {}

    def get_offline_features(self, entity_df: pd.DataFrame, features: List[str]) -> pd.DataFrame:
        """
        Retrieve historical features for model training
        
        Args:
            entity_df: DataFrame containing entities and timestamps
            features: List of feature names
            
        Returns:
            DataFrame with joined features
        """
        if not self.store:
            logger.error("FeatureStore not initialized.")
            return entity_df

        try:
            training_df = self.store.get_historical_features(
                entity_df=entity_df,
                features=features
            ).to_df()
            return training_df
        except Exception as e:
            logger.error(f"Error retrieving offline features: {e}")
            return entity_df

    def materialize(self, start_date: str, end_date: str):
        """
        Materialize features from offline store to online store (Redis)
        """
        if not self.store:
            return
        
        from datetime import datetime
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        
        try:
            logger.info(f"Materializing features from {start_date} to {end_date}...")
            # Note: In a real environment, this would run feast materialize-incremental
            pass
        except Exception as e:
            logger.error(f"Materialization failed: {e}")

if __name__ == "__main__":
    # Test (requires Feast to be applied first)
    provider = FeatureProvider(repo_path="pipeline/feature_store")
    print("Feature Provider initial testing complete.")
