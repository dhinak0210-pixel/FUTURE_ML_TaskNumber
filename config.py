"""
Configuration Management Module
Loads and validates all system configurations
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional
import yaml
from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings
from functools import lru_cache


class DatabaseConfig(BaseModel):
    """Database configuration"""
    url: str
    pool_size: int = 20
    max_overflow: int = 10
    echo: bool = False


class RedisConfig(BaseModel):
    """Redis configuration"""
    url: str
    cache_ttl: int = 3600
    max_connections: int = 50


class MLflowConfig(BaseModel):
    """MLflow configuration"""
    tracking_uri: str
    experiment_name: str
    artifact_location: Optional[str] = None


class APIConfig(BaseModel):
    """API configuration"""
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4
    reload: bool = False


class SecurityConfig(BaseModel):
    """Security configuration"""
    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7


class Settings(BaseSettings):
    """Main application settings"""
    
    # Application
    app_name: str = "LuxuryDemandAI"
    app_version: str = "2.0.0"
    environment: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    
    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 4
    api_reload: bool = False
    
    # Security
    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    
    # Database
    database_url: str
    database_pool_size: int = 20
    database_max_overflow: int = 10
    
    # Redis
    redis_url: str
    redis_cache_ttl: int = 3600
    redis_max_connections: int = 50
    
    # MLflow
    mlflow_tracking_uri: str
    mlflow_experiment_name: str
    mlflow_artifact_location: Optional[str] = None
    
    # Model Configuration
    default_forecast_horizon: int = 30
    default_confidence_level: float = 0.95
    min_training_samples: int = 730
    retrain_threshold_wape: float = 0.12
    drift_detection_threshold: float = 0.5
    
    # Business Rules
    service_level_target: float = 0.95
    holding_cost_rate: float = 0.25
    emergency_procurement_threshold: float = 100000
    auto_approval_confidence: float = 0.85
    
    # External APIs
    weather_api_key: Optional[str] = None
    weather_api_url: Optional[str] = None
    holiday_api_key: Optional[str] = None
    erp_api_url: Optional[str] = None
    erp_api_key: Optional[str] = None
    pos_access_token: Optional[str] = None
    
    # Monitoring
    prometheus_port: int = 9090
    grafana_url: Optional[str] = None
    sentry_dsn: Optional[str] = None
    alert_email: Optional[str] = None
    slack_webhook_url: Optional[str] = None
    pagerduty_api_key: Optional[str] = None
    
    # Feature Store (Feast)
    feast_repo_path: Optional[str] = "./pipeline/feature_store"
    feast_online_store: Optional[str] = "redis"
    feast_offline_store: Optional[str] = "postgresql"
    
    # Kafka
    kafka_bootstrap_servers: Optional[str] = None
    kafka_consumer_group: Optional[str] = None
    kafka_topic_sales: Optional[str] = "sales-transactions"
    kafka_topic_inventory: Optional[str] = "inventory-updates"
    
    # Prefect
    prefect_api_url: Optional[str] = None
    prefect_workspace: Optional[str] = None
    
    # Data Quality
    data_quality_checks_enabled: bool = True
    anomaly_detection_threshold: float = 3.0
    missing_data_threshold: float = 0.1

    # Cloud Storage
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-east-1"
    s3_bucket_name: Optional[str] = None
    s3_model_bucket: Optional[str] = None
    
    # Performance
    max_workers: int = 8
    batch_size: int = 1000
    cache_enabled: bool = True
    async_enabled: bool = True
    
    # Continuous Learning
    auto_retrain_enabled: bool = True
    retrain_schedule: str = "0 2 * * 0"
    champion_challenger_enabled: bool = True
    canary_rollout_percentage: int = 10
    canary_observation_hours: int = 24
    
    # Feature Flags
    enable_hierarchical_forecasting: bool = True
    enable_dynamic_pricing: bool = True
    enable_causal_inference: bool = False
    enable_graph_neural_networks: bool = False
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


class ConfigLoader:
    """Loads and manages YAML configuration files"""
    
    def __init__(self, config_dir: str = "configs"):
        self.config_dir = Path(config_dir)
        self._configs: Dict[str, Any] = {}
    
    @lru_cache(maxsize=10)
    def load_yaml(self, filename: str) -> Dict[str, Any]:
        """Load YAML configuration file"""
        filepath = self.config_dir / filename
        
        if not filepath.exists():
            raise FileNotFoundError(f"Configuration file not found: {filepath}")
        
        with open(filepath, 'r') as f:
            config = yaml.safe_load(f)
        
        return config
    
    def get_model_config(self) -> Dict[str, Any]:
        """Get model configuration"""
        if 'model' not in self._configs:
            self._configs['model'] = self.load_yaml('model_config.yaml')
        return self._configs['model']
    
    def get_feature_config(self) -> Dict[str, Any]:
        """Get feature engineering configuration"""
        if 'feature' not in self._configs:
            self._configs['feature'] = self.load_yaml('feature_config.yaml')
        return self._configs['feature']
    
    def get_business_rules(self) -> Dict[str, Any]:
        """Get business rules configuration"""
        if 'business' not in self._configs:
            self._configs['business'] = self.load_yaml('business_rules.yaml')
        return self._configs['business']
    
    def reload(self):
        """Reload all configurations"""
        self._configs.clear()
        self.load_yaml.cache_clear()


# Global instances
@lru_cache()
def get_settings() -> Settings:
    """Get application settings (cached)"""
    return Settings()


@lru_cache()
def get_config_loader() -> ConfigLoader:
    """Get configuration loader (cached)"""
    return ConfigLoader()


# Convenience functions
def get_model_config() -> Dict[str, Any]:
    """Get model configuration"""
    return get_config_loader().get_model_config()


def get_feature_config() -> Dict[str, Any]:
    """Get feature configuration"""
    return get_config_loader().get_feature_config()


def get_business_rules() -> Dict[str, Any]:
    """Get business rules"""
    return get_config_loader().get_business_rules()


if __name__ == "__main__":
    # Test configuration loading
    settings = get_settings()
    print(f"App: {settings.app_name} v{settings.app_version}")
    print(f"Environment: {settings.environment}")
    
    model_config = get_model_config()
    print(f"Ensemble enabled: {model_config['ensemble']['enabled']}")
    
    feature_config = get_feature_config()
    print(f"Temporal features enabled: {feature_config['temporal_features']['enabled']}")
    
    business_rules = get_business_rules()
    print(f"Service level target: {business_rules['inventory']['service_level']['default']}")
