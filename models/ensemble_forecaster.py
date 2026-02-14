"""
Ultra-Luxury Ensemble Forecasting Model
Multi-model ensemble with uncertainty quantification
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from abc import ABC, abstractmethod
from loguru import logger

try:
    from prophet import Prophet
except ImportError:
    Prophet = None

try:
    import lightgbm as lgb
except ImportError:
    lgb = None

try:
    import xgboost as xgb
except ImportError:
    xgb = None

from config import get_model_config


@dataclass
class ForecastOutput:
    """Forecast output with uncertainty quantification"""
    point_estimate: np.ndarray
    lower_bound: np.ndarray
    upper_bound: np.ndarray
    confidence: float
    uncertainty: float
    horizon_days: int
    model_contributions: Dict[str, float]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'point_estimate': self.point_estimate.tolist(),
            'lower_bound': self.lower_bound.tolist(),
            'upper_bound': self.upper_bound.tolist(),
            'confidence': self.confidence,
            'uncertainty': self.uncertainty,
            'horizon_days': self.horizon_days,
            'model_contributions': self.model_contributions,
            'metadata': self.metadata
        }


class BaseForecaster(ABC):
    """Base class for all forecasting models"""
    
    def __init__(self, name: str, config: Dict):
        self.name = name
        self.config = config
        self.model = None
        self.is_fitted = False
    
    @abstractmethod
    def fit(self, X: pd.DataFrame, y: pd.Series) -> 'BaseForecaster':
        """Fit the model"""
        pass
    
    @abstractmethod
    def predict(self, X: pd.DataFrame, horizon: int = 30) -> np.ndarray:
        """Generate predictions"""
        pass
    
    def get_feature_importance(self) -> Optional[Dict[str, float]]:
        """Get feature importance if available"""
        return None


class ProphetForecaster(BaseForecaster):
    """Prophet model for trend + seasonality baseline"""
    
    def __init__(self, config: Dict):
        super().__init__("Prophet", config)
        
        if Prophet is None:
            raise ImportError("Prophet not installed. Install with: pip install prophet")
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> 'ProphetForecaster':
        """Fit Prophet model"""
        logger.info(f"Fitting {self.name} model...")
        
        # Prepare data for Prophet
        df = pd.DataFrame({
            'ds': X.index if isinstance(X.index, pd.DatetimeIndex) else pd.date_range(start='2020-01-01', periods=len(X)),
            'y': y.values
        })
        
        # Initialize Prophet
        self.model = Prophet(
            growth=self.config.get('growth', 'linear'),
            seasonality_mode=self.config.get('seasonality_mode', 'multiplicative'),
            yearly_seasonality=self.config.get('yearly_seasonality', 'auto'),
            weekly_seasonality=self.config.get('weekly_seasonality', 'auto'),
            daily_seasonality=self.config.get('daily_seasonality', False),
            interval_width=self.config.get('interval_width', 0.95)
        )
        
        # Fit model
        self.model.fit(df)
        self.is_fitted = True
        
        logger.info(f"{self.name} model fitted successfully")
        return self
    
    def predict(self, X: pd.DataFrame, horizon: int = 30) -> np.ndarray:
        """Generate predictions"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        # Create future dataframe
        future = self.model.make_future_dataframe(periods=horizon)
        
        # Predict
        forecast = self.model.predict(future)
        
        # Return last 'horizon' predictions
        return forecast['yhat'].values[-horizon:]


class LightGBMForecaster(BaseForecaster):
    """LightGBM for feature interactions"""
    
    def __init__(self, config: Dict):
        super().__init__("LightGBM", config)
        
        if lgb is None:
            raise ImportError("LightGBM not installed. Install with: pip install lightgbm")
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> 'LightGBMForecaster':
        """Fit LightGBM model"""
        logger.info(f"Fitting {self.name} model...")
        
        # Prepare parameters
        params = {
            'objective': self.config.get('objective', 'regression'),
            'metric': self.config.get('metric', 'rmse'),
            'boosting_type': self.config.get('boosting_type', 'gbdt'),
            'num_leaves': self.config.get('num_leaves', 31),
            'learning_rate': self.config.get('learning_rate', 0.05),
            'n_estimators': self.config.get('n_estimators', 500),
            'verbose': self.config.get('verbose', -1)
        }
        
        # Initialize and fit
        self.model = lgb.LGBMRegressor(**params)
        self.model.fit(X, y)
        self.is_fitted = True
        
        logger.info(f"{self.name} model fitted successfully")
        return self
    
    def predict(self, X: pd.DataFrame, horizon: int = 30) -> np.ndarray:
        """Generate predictions"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        return self.model.predict(X[-horizon:])
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance"""
        if not self.is_fitted:
            return {}
        
        importance = self.model.feature_importances_
        feature_names = self.model.feature_name_
        
        return dict(zip(feature_names, importance))


class XGBoostForecaster(BaseForecaster):
    """XGBoost meta-learner"""
    
    def __init__(self, config: Dict):
        super().__init__("XGBoost", config)
        
        if xgb is None:
            raise ImportError("XGBoost not installed. Install with: pip install xgboost")
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> 'XGBoostForecaster':
        """Fit XGBoost model"""
        logger.info(f"Fitting {self.name} model...")
        
        # Prepare parameters
        params = {
            'objective': self.config.get('objective', 'reg:squarederror'),
            'max_depth': self.config.get('max_depth', 6),
            'learning_rate': self.config.get('learning_rate', 0.05),
            'n_estimators': self.config.get('n_estimators', 500),
            'subsample': self.config.get('subsample', 0.8),
            'colsample_bytree': self.config.get('colsample_bytree', 0.8)
        }
        
        # Initialize and fit
        self.model = xgb.XGBRegressor(**params)
        self.model.fit(X, y)
        self.is_fitted = True
        
        logger.info(f"{self.name} model fitted successfully")
        return self
    
    def predict(self, X: pd.DataFrame, horizon: int = 30) -> np.ndarray:
        """Generate predictions"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before prediction")
        
        return self.model.predict(X[-horizon:])
    
    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance"""
        if not self.is_fitted:
            return {}
        
        importance = self.model.feature_importances_
        feature_names = self.model.get_booster().feature_names
        
        return dict(zip(feature_names, importance))


class UltraLuxuryForecaster:
    """
    Hierarchical Ensemble Forecasting System
    
    Symphony of models working in harmony:
    - Level 1: Prophet (trend + seasonality baseline)
    - Level 2: LightGBM (feature interactions)
    - Level 3: XGBoost (meta-learner for optimal weighting)
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize ensemble"""
        self.config = config or get_model_config()
        
        # Initialize base models
        self.models: Dict[str, BaseForecaster] = {}
        
        if self.config['prophet']['enabled'] and Prophet:
            self.models['prophet'] = ProphetForecaster(self.config['prophet'])
        
        if self.config['lightgbm']['enabled'] and lgb:
            self.models['lightgbm'] = LightGBMForecaster(self.config['lightgbm'])
        
        # Meta-learner
        if self.config['ensemble']['enabled'] and xgb:
            self.meta_learner = XGBoostForecaster(self.config['xgboost'])
        else:
            self.meta_learner = None
        
        self.is_fitted = False
        
        logger.info(f"Initialized ensemble with {len(self.models)} base models")
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> 'UltraLuxuryForecaster':
        """
        Fit all models in the ensemble
        
        Args:
            X: Feature matrix
            y: Target variable
        """
        logger.info("=" * 60)
        logger.info("TRAINING ULTRA-LUXURY ENSEMBLE")
        logger.info("=" * 60)
        
        # Fit base models
        base_predictions = {}
        for name, model in self.models.items():
            try:
                model.fit(X, y)
                # Get in-sample predictions for meta-learner
                if hasattr(model, 'predict'):
                    base_predictions[name] = model.predict(X, len(X))
            except Exception as e:
                logger.error(f"Error fitting {name}: {e}")
        
        # Fit meta-learner on base predictions
        if self.meta_learner and len(base_predictions) > 1:
            meta_features = pd.DataFrame(base_predictions)
            self.meta_learner.fit(meta_features, y)
        
        self.is_fitted = True
        logger.info("Ensemble training complete!")
        
        return self
    
    def predict(
        self,
        X: pd.DataFrame,
        horizon: int = 30,
        quantiles: List[float] = [0.05, 0.95]
    ) -> ForecastOutput:
        """
        Generate ensemble forecast with uncertainty quantification
        
        Args:
            X: Feature matrix
            horizon: Forecast horizon in days
            quantiles: Prediction interval quantiles
        
        Returns:
            ForecastOutput with point estimates and uncertainty
        """
        if not self.is_fitted:
            raise ValueError("Ensemble must be fitted before prediction")
        
        logger.info(f"Generating {horizon}-day forecast...")
        
        # Get predictions from all base models
        base_predictions = {}
        for name, model in self.models.items():
            try:
                pred = model.predict(X, horizon)
                base_predictions[name] = pred
                logger.info(f"{name}: Mean={np.mean(pred):.2f}, Std={np.std(pred):.2f}")
            except Exception as e:
                logger.error(f"Error predicting with {name}: {e}")
        
        if not base_predictions:
            raise ValueError("No valid predictions from base models")
        
        # Meta-learner combines predictions
        if self.meta_learner and len(base_predictions) > 1:
            meta_features = pd.DataFrame(base_predictions)
            final_prediction = self.meta_learner.predict(meta_features, horizon)
            
            # Model contributions (feature importance from meta-learner)
            contributions = self.meta_learner.get_feature_importance()
        else:
            # Simple average if no meta-learner
            predictions_array = np.array(list(base_predictions.values()))
            final_prediction = np.mean(predictions_array, axis=0)
            contributions = {name: 1.0 / len(base_predictions) for name in base_predictions}
        
        # Uncertainty quantification
        predictions_array = np.array(list(base_predictions.values()))
        prediction_std = np.std(predictions_array, axis=0)
        
        # Prediction intervals
        lower_bound = np.percentile(predictions_array, quantiles[0] * 100, axis=0)
        upper_bound = np.percentile(predictions_array, quantiles[1] * 100, axis=0)
        
        # Calculate confidence and uncertainty
        mean_std = np.mean(prediction_std)
        mean_pred = np.mean(final_prediction)
        uncertainty = mean_std / mean_pred if mean_pred > 0 else 1.0
        confidence = max(0.0, min(1.0, 1.0 - uncertainty))
        
        logger.info(f"Forecast complete: Confidence={confidence:.2%}, Uncertainty={uncertainty:.2%}")
        
        return ForecastOutput(
            point_estimate=final_prediction,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            confidence=confidence,
            uncertainty=uncertainty,
            horizon_days=horizon,
            model_contributions=contributions,
            metadata={
                'n_models': len(base_predictions),
                'models_used': list(base_predictions.keys()),
                'mean_prediction': float(mean_pred),
                'std_prediction': float(mean_std)
            }
        )
    
    def explain_weights(self) -> Dict[str, float]:
        """Get model contribution weights"""
        if self.meta_learner:
            return self.meta_learner.get_feature_importance()
        return {name: 1.0 / len(self.models) for name in self.models}


if __name__ == "__main__":
    # Test the ensemble
    logger.info("Testing Ultra-Luxury Forecaster...")
    
    # Generate synthetic data
    np.random.seed(42)
    dates = pd.date_range('2022-01-01', periods=365, freq='D')
    
    # Trend + seasonality + noise
    trend = np.linspace(100, 150, 365)
    seasonality = 20 * np.sin(2 * np.pi * np.arange(365) / 365)
    noise = np.random.normal(0, 5, 365)
    sales = trend + seasonality + noise
    
    # Create DataFrame
    df = pd.DataFrame({
        'date': dates,
        'sales': sales,
        'day_of_week': dates.dayofweek,
        'month': dates.month,
        'is_weekend': dates.dayofweek >= 5
    })
    df.set_index('date', inplace=True)
    
    # Split data
    train_size = int(0.8 * len(df))
    X_train = df.iloc[:train_size].drop('sales', axis=1)
    y_train = df.iloc[:train_size]['sales']
    X_test = df.iloc[train_size:].drop('sales', axis=1)
    
    # Train ensemble
    forecaster = UltraLuxuryForecaster()
    forecaster.fit(X_train, y_train)
    
    # Generate forecast
    forecast = forecaster.predict(X_test, horizon=30)
    
    print("\n" + "=" * 60)
    print("FORECAST RESULTS")
    print("=" * 60)
    print(f"Horizon: {forecast.horizon_days} days")
    print(f"Mean Prediction: {forecast.metadata['mean_prediction']:.2f}")
    print(f"Confidence: {forecast.confidence:.2%}")
    print(f"Uncertainty: {forecast.uncertainty:.2%}")
    print(f"\nModel Contributions:")
    for model, weight in forecast.model_contributions.items():
        print(f"  {model}: {weight:.3f}")
