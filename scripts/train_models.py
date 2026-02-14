"""
Model Training Script
Train forecasting models on historical data with MLflow tracking
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Tuple, List
import mlflow
import mlflow.sklearn
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import mean_absolute_error, mean_squared_error
from loguru import logger

from models.ensemble_forecaster import UltraLuxuryForecaster
from config import get_settings

logger.add("logs/model_training.log", rotation="10 MB")


def calculate_wape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Calculate Weighted Absolute Percentage Error"""
    return np.sum(np.abs(y_true - y_pred)) / np.sum(np.abs(y_true))


def calculate_mase(y_true: np.ndarray, y_pred: np.ndarray, y_train: np.ndarray) -> float:
    """Calculate Mean Absolute Scaled Error"""
    mae = mean_absolute_error(y_true, y_pred)
    naive_mae = mean_absolute_error(y_train[1:], y_train[:-1])
    return mae / naive_mae if naive_mae > 0 else np.inf


def load_training_data(data_path: str = "data/processed/training_data.csv") -> pd.DataFrame:
    """Load and prepare training data"""
    logger.info(f"Loading training data from {data_path}")
    
    df = pd.read_csv(data_path)
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date')
    
    logger.info(f"Loaded {len(df)} records")
    logger.info(f"Date range: {df['date'].min()} to {df['date'].max()}")
    logger.info(f"Unique SKUs: {df['sku_id'].nunique()}")
    
    return df


def prepare_features_target(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """Prepare features and target variable"""
    
    # Define feature columns (exclude target and identifiers)
    exclude_cols = ['sales', 'sku_id', 'store_id', 'date']
    feature_cols = [col for col in df.columns if col not in exclude_cols]
    
    X = df[feature_cols]
    y = df['sales']
    
    logger.info(f"Features: {len(feature_cols)} columns")
    logger.info(f"Target: sales (mean={y.mean():.2f}, std={y.std():.2f})")
    
    return X, y


def train_with_cross_validation(
    X: pd.DataFrame,
    y: pd.Series,
    n_splits: int = 5,
    horizon: int = 30
) -> Tuple[UltraLuxuryForecaster, List[float]]:
    """
    Train model with time series cross-validation
    
    Args:
        X: Feature matrix
        y: Target variable
        n_splits: Number of CV splits
        horizon: Forecast horizon in days
        
    Returns:
        Trained forecaster and list of WAPE scores
    """
    logger.info(f"Starting time series cross-validation with {n_splits} splits")
    
    tscv = TimeSeriesSplit(n_splits=n_splits)
    wape_scores = []
    mase_scores = []
    mae_scores = []
    rmse_scores = []
    
    for fold, (train_idx, test_idx) in enumerate(tscv.split(X), 1):
        logger.info(f"Training fold {fold}/{n_splits}")
        
        X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
        y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
        
        # Train forecaster
        forecaster = UltraLuxuryForecaster()
        forecaster.fit(X_train, y_train)
        
        # Generate forecast
        forecast = forecaster.predict(X_test, horizon=min(horizon, len(X_test)))
        
        # Calculate metrics
        actual = y_test[:len(forecast.point_estimate)]
        predicted = forecast.point_estimate
        
        wape = calculate_wape(actual.values, predicted)
        mase = calculate_mase(actual.values, predicted, y_train.values)
        mae = mean_absolute_error(actual, predicted)
        rmse = np.sqrt(mean_squared_error(actual, predicted))
        
        wape_scores.append(wape)
        mase_scores.append(mase)
        mae_scores.append(mae)
        rmse_scores.append(rmse)
        
        logger.info(f"Fold {fold} - WAPE: {wape:.4f}, MASE: {mase:.4f}, MAE: {mae:.2f}, RMSE: {rmse:.2f}")
    
    # Train final model on all data
    logger.info("Training final model on full dataset")
    final_forecaster = UltraLuxuryForecaster()
    final_forecaster.fit(X, y)
    
    # Log average metrics
    logger.info(f"Average WAPE: {np.mean(wape_scores):.4f} ± {np.std(wape_scores):.4f}")
    logger.info(f"Average MASE: {np.mean(mase_scores):.4f} ± {np.std(mase_scores):.4f}")
    logger.info(f"Average MAE: {np.mean(mae_scores):.2f} ± {np.std(mae_scores):.2f}")
    logger.info(f"Average RMSE: {np.mean(rmse_scores):.2f} ± {np.std(rmse_scores):.2f}")
    
    return final_forecaster, wape_scores, {
        'wape': wape_scores,
        'mase': mase_scores,
        'mae': mae_scores,
        'rmse': rmse_scores
    }


def main():
    """Main training pipeline"""
    logger.info("="*60)
    logger.info("MODEL TRAINING PIPELINE")
    logger.info("="*60)
    
    # Load settings
    settings = get_settings()
    
    # Set up MLflow
    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(settings.mlflow_experiment_name)
    
    # Load data
    df = load_training_data()
    
    # Prepare features and target
    X, y = prepare_features_target(df)
    
    # Start MLflow run
    with mlflow.start_run(run_name=f"training_{datetime.now().strftime('%Y%m%d_%H%M%S')}"):
        # Log parameters
        mlflow.log_param("n_samples", len(df))
        mlflow.log_param("n_features", X.shape[1])
        mlflow.log_param("date_range", f"{df['date'].min()} to {df['date'].max()}")
        mlflow.log_param("n_skus", df['sku_id'].nunique() if 'sku_id' in df.columns else 1)
        
        # Train with cross-validation
        forecaster, wape_scores, all_metrics = train_with_cross_validation(X, y, n_splits=5, horizon=30)
        
        # Log metrics
        mlflow.log_metric("wape_mean", np.mean(all_metrics['wape']))
        mlflow.log_metric("wape_std", np.std(all_metrics['wape']))
        mlflow.log_metric("mase_mean", np.mean(all_metrics['mase']))
        mlflow.log_metric("mae_mean", np.mean(all_metrics['mae']))
        mlflow.log_metric("rmse_mean", np.mean(all_metrics['rmse']))
        
        # Log model
        mlflow.sklearn.log_model(forecaster, "ensemble_forecaster")
        
        # Save model locally
        model_dir = Path("models/cache")
        model_dir.mkdir(parents=True, exist_ok=True)
        
        import joblib
        model_path = model_dir / f"forecaster_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pkl"
        joblib.dump(forecaster, model_path)
        
        logger.info(f"Model saved to {model_path}")
        
        # Log artifacts
        mlflow.log_artifact(str(model_path))
        
        print("\n" + "="*60)
        print("✓ MODEL TRAINING COMPLETE")
        print("="*60)
        print(f"\nModel Performance:")
        print(f"  WAPE: {np.mean(all_metrics['wape']):.2%} ± {np.std(all_metrics['wape']):.2%}")
        print(f"  MASE: {np.mean(all_metrics['mase']):.4f}")
        print(f"  MAE: {np.mean(all_metrics['mae']):.2f}")
        print(f"  RMSE: {np.mean(all_metrics['rmse']):.2f}")
        print(f"\nModel saved to: {model_path}")
        print(f"MLflow tracking URI: {settings.mlflow_tracking_uri}")
        print("\nNext steps:")
        print("  1. Review model in MLflow UI: http://localhost:5000")
        print("  2. Deploy model to production")
        print("  3. Monitor performance and retrain as needed")
        print()


if __name__ == "__main__":
    main()
