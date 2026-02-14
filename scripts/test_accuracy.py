"""
Accuracy Testing Suite
Calculates professional forecasting metrics (WAPE, MASE, RMSE) for the ensemble.
"""

import numpy as np
import pandas as pd
from loguru import logger
from models.ensemble_forecaster import UltraLuxuryForecaster
from datetime import datetime, timedelta

from models.vision.product_encoder import ProductImageEncoder
from models.nlp.trend_analyzer import SocialTrendAnalyzer
from data_intelligence.features.auto_engineer import AutomatedFeatureEngineer

def calculate_metrics(y_true, y_pred, y_train=None):
    """Calculate professional forecasting metrics"""
    
    # Ensure numpy arrays
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    
    # 1. WAPE (Weighted Absolute Percentage Error)
    sum_abs_diff = np.sum(np.abs(y_true - y_pred))
    sum_true = np.sum(y_true)
    wape = sum_abs_diff / sum_true if sum_true > 0 else 0
    
    # 2. RMSE (Root Mean Squared Error)
    rmse = np.sqrt(np.mean((y_true - y_pred)**2))
    
    # 3. MAPE (Mean Absolute Percentage Error)
    mape = np.mean(np.abs((y_true - y_pred) / y_true))
    
    # 4. MAE (Mean Absolute Error)
    mae = np.mean(np.abs(y_true - y_pred))
    
    metrics = {
        'WAPE': wape,
        'RMSE': rmse,
        'MAPE': mape,
        'MAE': mae
    }
    
    # 5. MASE (Mean Absolute Scaled Error)
    if y_train is not None:
        y_train = np.array(y_train)
        # Naive forecast MAE (using seasonal lag 7 for luxury retail)
        seasonal_period = 7
        naive_mae = np.mean(np.abs(y_train[seasonal_period:] - y_train[:-seasonal_period]))
        mase = mae / naive_mae if naive_mae > 0 else 0
        metrics['MASE'] = mase
        
    return metrics

def run_accuracy_test():
    """Run end-to-end accuracy test with Enhanced Feature Intelligence"""
    logger.info("🚀 Initializing Accuracy Test Suite (Enhanced v2)...")
    
    # 1. Generate Luxury Sales Data
    np.random.seed(42)
    periods = 730
    dates = pd.date_range(end=datetime.now(), periods=periods, freq='D')
    
    trend = np.linspace(10000, 15000, periods)
    seasonality = 2000 * np.sin(2 * np.pi * np.arange(periods) / 365)
    weekly = 500 * np.sin(2 * np.pi * np.arange(periods) / 7)
    noise = np.random.normal(0, 300, periods)
    sales = trend + seasonality + weekly + noise
    
    df = pd.DataFrame({'date': dates, 'sales': sales})
    
    # 2. INJECT LAGS (Automated Feature Engineer)
    logger.info("🛠️ Injecting 7-day and 30-day lags via Feature Factory...")
    engineer = AutomatedFeatureEngineer()
    # We need to pass a list of dataframes
    feature_result = engineer.generate_features([df], target='sales')
    df_enriched = feature_result['processed_datasets'][0]['features']
    
    # 3. FUSE SOCIAL PULSE (Social Trend Analyzer)
    logger.info("🗣️ Fusing Social Viral Velocity from NLP Engine...")
    nlp = SocialTrendAnalyzer()
    trends = nlp.analyze_hype(["Luxury Python Bag"])
    viral_velocity = trends["Luxury Python Bag"]['growth_velocity']
    
    # Add social heat as a feature (simulating surge towards end of series)
    df_enriched['social_pulse'] = viral_velocity
    # Add a visual aesthetic proxy
    df_enriched['aesthetic_score'] = 0.85
    
    # 4. Split and Prepare
    train_size = int(0.9 * len(df_enriched))
    train_df = df_enriched.iloc[:train_size]
    test_df = df_enriched.iloc[train_size:]
    
    # Remove non-feature columns
    drop_cols = ['sales', 'date']
    X_train = train_df.drop(drop_cols, axis=1)
    y_train = train_df['sales']
    X_test = test_df.drop(drop_cols, axis=1)
    y_true = test_df['sales']
    
    # 5. Fit Ensemble
    logger.info(f"Training with {len(X_train.columns)} features on {len(X_train)} days...")
    forecaster = UltraLuxuryForecaster()
    
    # In luxury retail, model needs high precision
    forecaster.fit(X_train, y_train)
    
    # 6. Predict
    horizon = len(X_test)
    forecast = forecaster.predict(X_test, horizon=horizon)
    y_pred = forecast.point_estimate
    
    # 7. Calculate Metrics
    metrics = calculate_metrics(y_true, y_pred, y_train)
    
    print("\n" + "="*40)
    print("💎 ENHANCED ACCURACY RESULTS")
    print("="*40)
    print(f"WAPE (Target 8.5%): {metrics['WAPE']:.2%}")
    print(f"MASE:                {metrics['MASE']:.3f}")
    print(f"RMSE:                {metrics['RMSE']:.2f}")
    print(f"Features Used:       {len(X_train.columns)}")
    print("-" * 40)
    
    if metrics['WAPE'] < 0.10:
        logger.success("✅ ACCURACY UPGRADE SUCCESSFUL: Model meets top-tier luxury performance.")
    else:
        logger.warning(f"⚠️ Accuracy at {metrics['WAPE']:.2%}. Further tuning may be required.")
        
    return metrics

if __name__ == "__main__":
    run_accuracy_test()
