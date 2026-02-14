"""
API Schemas for Luxury Demand Forecasting System
"""

from pydantic import BaseModel, Field, validator
from typing import Dict, List, Optional, Any
from datetime import datetime
from enum import Enum


class ActionTypeEnum(str, Enum):
    """Action types"""
    NO_ACTION = "NO_ACTION"
    STANDARD_PO = "STANDARD_PO"
    EMERGENCY_PROCUREMENT = "EMERGENCY_PROCUREMENT"
    BULK_ORDER = "BULK_ORDER"
    PROMOTION_TRIGGER = "PROMOTION_TRIGGER"
    CLEARANCE_SALE = "CLEARANCE_SALE"
    LIQUIDATION = "LIQUIDATION"


class SupplierTypeEnum(str, Enum):
    """Supplier types"""
    PREFERRED_VENDOR = "preferred_vendor"
    PREMIUM_EXPRESS = "premium_express"
    BULK_DISCOUNT = "bulk_discount"
    LIQUIDATION_PARTNER = "liquidation_partner"


# Request Schemas

class ForecastRequest(BaseModel):
    """Request for demand forecast"""
    sku_id: str = Field(..., description="SKU identifier")
    store_id: str = Field(..., description="Store identifier")
    horizon_days: int = Field(30, ge=1, le=365, description="Forecast horizon in days")
    confidence_threshold: float = Field(0.85, ge=0.0, le=1.0, description="Minimum confidence for auto-execution")
    include_features: bool = Field(False, description="Include feature importance in response")
    
    class Config:
        json_schema_extra = {
            "example": {
                "sku_id": "SKU-12345",
                "store_id": "STORE-001",
                "horizon_days": 30,
                "confidence_threshold": 0.85,
                "include_features": False
            }
        }


class InventoryStateRequest(BaseModel):
    """Current inventory state"""
    sku_id: str
    current_stock: float = Field(..., ge=0)
    unit_cost: float = Field(..., gt=0)
    unit_price: float = Field(..., gt=0)
    lead_time_days: int = Field(..., ge=1)
    supplier_id: str
    days_to_expiry: Optional[int] = Field(None, ge=0)
    obsolete_risk: float = Field(0.0, ge=0.0, le=1.0)
    
    @validator('unit_price')
    def price_must_exceed_cost(cls, v, values):
        if 'unit_cost' in values and v <= values['unit_cost']:
            raise ValueError('unit_price must be greater than unit_cost')
        return v


class IntelligentForecastRequest(BaseModel):
    """Combined forecast and action request"""
    forecast: ForecastRequest
    inventory: InventoryStateRequest
    service_level: Optional[float] = Field(None, ge=0.0, le=1.0)
    auto_execute: bool = Field(False, description="Auto-execute if confidence is high")


# Response Schemas

class ForecastResponse(BaseModel):
    """Forecast response"""
    point_estimate: List[float]
    lower_bound: List[float]
    upper_bound: List[float]
    confidence: float
    uncertainty: float
    horizon_days: int
    model_contributions: Dict[str, float]
    metadata: Dict[str, Any]
    
    class Config:
        json_schema_extra = {
            "example": {
                "point_estimate": [100.5, 102.3, 98.7],
                "lower_bound": [85.2, 87.1, 83.5],
                "upper_bound": [115.8, 117.5, 113.9],
                "confidence": 0.92,
                "uncertainty": 0.15,
                "horizon_days": 30,
                "model_contributions": {
                    "prophet": 0.35,
                    "lightgbm": 0.40,
                    "xgboost": 0.25
                },
                "metadata": {
                    "n_models": 3,
                    "mean_prediction": 100.5
                }
            }
        }


class ActionResponse(BaseModel):
    """Action recommendation response"""
    action: ActionTypeEnum
    quantity: float = 0.0
    supplier: Optional[SupplierTypeEnum] = None
    confidence: float
    approval_required: bool
    financial_impact: float
    reasoning: str
    metadata: Dict[str, Any]
    execution_id: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "action": "STANDARD_PO",
                "quantity": 500,
                "supplier": "preferred_vendor",
                "confidence": 0.92,
                "approval_required": False,
                "financial_impact": 5000.0,
                "reasoning": "Stock below reorder point. Standard replenishment.",
                "metadata": {
                    "reorder_point": 300,
                    "safety_stock": 150
                },
                "execution_id": "exec-123456"
            }
        }


class IntelligentForecastResponse(BaseModel):
    """Combined intelligent forecast and action response"""
    forecast: ForecastResponse
    recommended_action: ActionResponse
    inventory_metrics: Dict[str, float]
    risk_assessment: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "forecast": {
                    "point_estimate": [100.5],
                    "confidence": 0.92
                },
                "recommended_action": {
                    "action": "STANDARD_PO",
                    "quantity": 500
                },
                "inventory_metrics": {
                    "safety_stock": 150,
                    "reorder_point": 300,
                    "days_of_supply": 45
                },
                "risk_assessment": {
                    "stockout_risk": "LOW",
                    "excess_risk": "MEDIUM"
                }
            }
        }


# Health & Status Schemas

class ModelHealth(BaseModel):
    """Model health status"""
    model_name: str
    status: str  # healthy, degraded, failed
    last_trained: Optional[datetime]
    performance_metrics: Dict[str, float]
    drift_detected: bool


class DataFreshness(BaseModel):
    """Data freshness status"""
    last_update: datetime
    age_hours: float
    is_stale: bool
    source: str


class HealthResponse(BaseModel):
    """System health response"""
    status: str  # healthy, degraded, unhealthy
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    models: List[ModelHealth]
    data_freshness: List[DataFreshness]
    drift_status: Dict[str, Any]
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "models": [
                    {
                        "model_name": "ensemble",
                        "status": "healthy",
                        "performance_metrics": {"wape": 0.08},
                        "drift_detected": False
                    }
                ],
                "data_freshness": [
                    {
                        "source": "sales_data",
                        "age_hours": 2.5,
                        "is_stale": False
                    }
                ]
            }
        }


# Feedback Schemas

class FeedbackRequest(BaseModel):
    """Feedback on prediction/action"""
    execution_id: str
    actual_demand: Optional[List[float]] = None
    action_taken: Optional[str] = None
    outcome: str  # success, partial, failure
    actual_financial_impact: Optional[float] = None
    notes: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class FeedbackResponse(BaseModel):
    """Feedback acknowledgment"""
    execution_id: str
    status: str
    regret_calculated: bool
    retrain_triggered: bool
    message: str


# Business Intelligence Schemas

class BusinessSummary(BaseModel):
    """Executive business summary"""
    forecast_summary: Dict[str, Any]
    inventory_actions: Dict[str, Any]
    risk_alerts: Dict[str, Any]
    performance_metrics: Dict[str, float]
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "forecast_summary": {
                    "next_30_days_revenue": "$2.4M (±$180k)",
                    "growth_vs_last_year": "+12.3%",
                    "confidence_level": "94.5%"
                },
                "inventory_actions": {
                    "auto_po_generated": 47,
                    "stockout_prevented": 12,
                    "estimated_savings": "$340k"
                },
                "risk_alerts": {
                    "high_uncertainty_skus": ["SKU-8842"],
                    "recommended_review": "Q3 demand softness"
                },
                "performance_metrics": {
                    "forecast_accuracy": 0.92,
                    "inventory_turnover": 12.5
                }
            }
        }
class SimulationRequest(BaseModel):
    """Request for 'What-If' scenario simulation"""
    forecast_request: IntelligentForecastRequest
    demand_multiplier: float = Field(1.0, gt=0, description="Multiply demand by this factor")
    supply_delay_days: int = Field(0, ge=0, description="Add these many days to lead time")
    cost_increase_pct: float = Field(0.0, ge=-1.0, description="Increase unit cost by this percentage")

class SimulationResponse(BaseModel):
    """Response for scenario simulation"""
    scenario: Dict[str, Any]
    recommendation_change: Dict[str, Any]
    financial_risk: Dict[str, Any]
    resilience_score: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Error Schemas

class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    detail: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: Optional[str] = None
