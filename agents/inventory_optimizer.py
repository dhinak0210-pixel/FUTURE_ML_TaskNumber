"""
Inventory Optimization Agent
Autonomous decision-making for inventory management
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, timedelta
from loguru import logger

from config import get_business_rules


class ActionType(Enum):
    """Types of inventory actions"""
    NO_ACTION = "NO_ACTION"
    STANDARD_PO = "STANDARD_PO"
    EMERGENCY_PROCUREMENT = "EMERGENCY_PROCUREMENT"
    BULK_ORDER = "BULK_ORDER"
    PROMOTION_TRIGGER = "PROMOTION_TRIGGER"
    CLEARANCE_SALE = "CLEARANCE_SALE"
    LIQUIDATION = "LIQUIDATION"


class SupplierType(Enum):
    """Supplier types"""
    PREFERRED_VENDOR = "preferred_vendor"
    PREMIUM_EXPRESS = "premium_express"
    BULK_DISCOUNT = "bulk_discount"
    LIQUIDATION_PARTNER = "liquidation_partner"


@dataclass
class ForecastResult:
    """Forecast result with uncertainty"""
    point_estimate: np.ndarray
    lower_bound: np.ndarray
    upper_bound: np.ndarray
    confidence: float
    uncertainty: float
    horizon_days: int
    
    def mean(self) -> float:
        """Get mean forecast"""
        return float(np.mean(self.point_estimate))
    
    def std(self) -> float:
        """Get standard deviation"""
        return float(np.std(self.point_estimate))


@dataclass
class InventoryState:
    """Current inventory state"""
    sku_id: str
    current_stock: float
    unit_cost: float
    unit_price: float
    lead_time_days: int
    supplier_id: str
    days_to_expiry: Optional[int] = None
    obsolete_risk: float = 0.0
    
    @property
    def margin(self) -> float:
        """Calculate profit margin"""
        return (self.unit_price - self.unit_cost) / self.unit_price if self.unit_price > 0 else 0.0


@dataclass
class Decision:
    """Inventory decision with detailed financial metrics"""
    action: ActionType
    quantity: float = 0.0
    supplier: Optional[SupplierType] = None
    confidence: float = 1.0
    approval_required: bool = False
    financial_impact: float = 0.0  # Total cash outlay or revenue impact
    
    # Enhanced Financial Metrics
    estimated_gross_profit: float = 0.0
    estimated_holding_costs: float = 0.0
    stockout_risk_cost: float = 0.0
    roi_percentage: float = 0.0
    
    reasoning: str = ""
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class InventoryOptimizer:
    """
    Intelligent Inventory Optimization Agent
    
    Makes autonomous decisions about:
    - When to reorder
    - How much to order
    - Which supplier to use
    - When to promote/liquidate
    - Pricing adjustments
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize optimizer with business rules"""
        self.config = config or get_business_rules()
        self.inventory_config = self.config['inventory']
        self.decision_config = self.config['decisions']
        self.cost_config = self.config['costs']
        
        logger.info("Inventory Optimizer initialized")
    
    def optimize(
        self,
        forecast: ForecastResult,
        inventory: InventoryState,
        service_level: Optional[float] = None
    ) -> Decision:
        """
        Main optimization logic
        
        Args:
            forecast: Demand forecast with uncertainty
            inventory: Current inventory state
            service_level: Target service level (default from config)
        
        Returns:
            Decision with recommended action
        """
        service_level = service_level or self.inventory_config['service_level']['default']
        
        # Calculate key inventory metrics
        safety_stock = self.calculate_dynamic_safety_stock(
            forecast, 
            inventory.lead_time_days,
            service_level
        )
        
        reorder_point = self.calculate_reorder_point(
            forecast,
            inventory.lead_time_days,
            safety_stock
        )
        
        eoq = self.calculate_eoq(
            forecast.mean(),
            inventory.unit_cost
        )
        
        logger.info(
            f"SKU {inventory.sku_id}: Stock={inventory.current_stock:.0f}, "
            f"ROP={reorder_point:.0f}, Safety={safety_stock:.0f}, EOQ={eoq:.0f}"
        )
        
        # Decision logic tree
        
        # CRITICAL: Emergency stockout imminent
        if inventory.current_stock < safety_stock:
            return self._emergency_procurement(
                inventory, reorder_point, eoq, forecast
            )
        
        # LOW: Standard reorder needed
        elif inventory.current_stock < reorder_point:
            return self._standard_procurement(
                inventory, reorder_point, eoq, forecast
            )
        
        # EXCESS: Liquidation opportunity
        elif inventory.current_stock > (reorder_point + 2 * safety_stock):
            return self._liquidation_decision(
                inventory, reorder_point, safety_stock, forecast
            )
        
        # OPTIMAL: No action needed
        else:
            return Decision(
                action=ActionType.NO_ACTION,
                confidence=forecast.confidence,
                reasoning="Inventory levels optimal",
                metadata={
                    'current_stock': inventory.current_stock,
                    'reorder_point': reorder_point,
                    'safety_stock': safety_stock
                }
            )
    
    def calculate_dynamic_safety_stock(
        self,
        forecast: ForecastResult,
        lead_time_days: int,
        service_level: float
    ) -> float:
        """
        Calculate dynamic safety stock based on forecast uncertainty
        
        Formula: Z * σ_demand * √lead_time * uncertainty_adjustment
        """
        # Get Z-score for service level
        z_scores = self.inventory_config['safety_stock']['z_score_mapping']
        z_score = z_scores.get(service_level, 1.645)
        
        # Demand standard deviation
        demand_std = forecast.std()
        
        # Lead time adjustment
        lead_time_factor = np.sqrt(lead_time_days)
        
        # Uncertainty adjustment
        uncertainty_multiplier = 1.0
        if forecast.uncertainty > 0.3:
            uncertainty_multiplier = self.inventory_config['safety_stock']['adjustment_factors']['high_uncertainty']
        
        safety_stock = z_score * demand_std * lead_time_factor * uncertainty_multiplier
        
        # Apply min/max constraints
        min_days = self.inventory_config['safety_stock']['min_days_of_supply']
        max_days = self.inventory_config['safety_stock']['max_days_of_supply']
        
        daily_demand = forecast.mean()
        safety_stock = np.clip(safety_stock, min_days * daily_demand, max_days * daily_demand)
        
        return float(safety_stock)
    
    def calculate_reorder_point(
        self,
        forecast: ForecastResult,
        lead_time_days: int,
        safety_stock: float
    ) -> float:
        """
        Calculate reorder point
        
        Formula: Lead_time_demand + Safety_stock
        """
        daily_demand = forecast.mean()
        lead_time_buffer = self.inventory_config['reorder_point']['lead_time_buffer']
        
        lead_time_demand = daily_demand * lead_time_days * lead_time_buffer
        reorder_point = lead_time_demand + safety_stock
        
        return float(reorder_point)
    
    def calculate_eoq(self, annual_demand: float, unit_cost: float) -> float:
        """
        Calculate Economic Order Quantity
        
        Formula: √((2 * D * S) / H)
        where D = annual demand, S = ordering cost, H = holding cost
        """
        if not self.inventory_config['eoq']['enabled']:
            return annual_demand / 12  # Monthly demand as fallback
        
        ordering_cost = self.cost_config['ordering']['fixed_cost']
        holding_cost_rate = self.cost_config['holding_cost']['storage_rate']
        holding_cost = unit_cost * holding_cost_rate
        
        if holding_cost <= 0:
            return annual_demand / 12
        
        eoq = np.sqrt((2 * annual_demand * ordering_cost) / holding_cost)
        
        # Apply constraints
        min_qty = self.inventory_config['eoq']['min_order_quantity']
        max_qty = self.inventory_config['eoq']['max_order_quantity']
        
        return float(np.clip(eoq, min_qty, max_qty))
    
    def _emergency_procurement(
        self,
        inventory: InventoryState,
        reorder_point: float,
        eoq: float,
        forecast: ForecastResult
    ) -> Decision:
        """Handle emergency procurement with detailed financial analysis"""
        config = self.decision_config['procurement']['emergency']
        
        # Calculate order quantity with buffer
        order_qty = max(eoq, reorder_point - inventory.current_stock)
        order_qty *= config['quantity_multiplier']
        
        # Financial metrics
        cost_premium = config['max_cost_premium']
        total_cost = order_qty * inventory.unit_cost * (1 + cost_premium)
        estimated_revenue = order_qty * inventory.unit_price
        gross_profit = estimated_revenue - total_cost
        
        # Risk of NOT doing this (Stockout cost)
        stockout_qty = max(0, forecast.mean() - inventory.current_stock)
        stockout_risk_cost = stockout_qty * (inventory.unit_price - inventory.unit_cost)
        
        roi = (gross_profit / total_cost) * 100 if total_cost > 0 else 0
        
        # Determine if approval needed
        approval_required = (
            config['approval_required'] or
            total_cost > self.config['approval_gates']['financial']['high']
        )
        
        return Decision(
            action=ActionType.EMERGENCY_PROCUREMENT,
            quantity=order_qty,
            supplier=SupplierType.PREMIUM_EXPRESS,
            confidence=forecast.confidence,
            approval_required=approval_required,
            financial_impact=total_cost,
            estimated_gross_profit=gross_profit,
            stockout_risk_cost=stockout_risk_cost,
            roi_percentage=roi,
            reasoning=f"CRITICAL: Stock below safety level. Emergency order of {order_qty:.0f} units to prevent stockout.",
            metadata={
                'current_stock': inventory.current_stock,
                'reorder_point': reorder_point,
                'cost_premium': cost_premium,
                'roi': f"{roi:.1f}%"
            }
        )
    
    def _standard_procurement(
        self,
        inventory: InventoryState,
        reorder_point: float,
        eoq: float,
        forecast: ForecastResult
    ) -> Decision:
        """Handle standard procurement with detailed financial analysis"""
        config = self.decision_config['procurement']['standard']
        
        # Calculate order quantity
        order_qty = max(eoq, reorder_point - inventory.current_stock)
        
        # Financial metrics
        total_cost = order_qty * inventory.unit_cost
        estimated_revenue = order_qty * inventory.unit_price
        gross_profit = estimated_revenue - total_cost
        
        # Holding costs for this batch
        storage_rate = self.cost_config['holding_cost']['storage_rate']
        holding_costs = total_cost * storage_rate
        
        roi = (gross_profit / total_cost) * 100 if total_cost > 0 else 0
        
        # Determine if approval needed
        approval_required = (
            config['approval_required'] or
            total_cost > self.config['approval_gates']['financial']['medium']
        )
        
        return Decision(
            action=ActionType.STANDARD_PO,
            quantity=order_qty,
            supplier=SupplierType.PREFERRED_VENDOR,
            confidence=forecast.confidence,
            approval_required=approval_required,
            financial_impact=total_cost,
            estimated_gross_profit=gross_profit,
            estimated_holding_costs=holding_costs,
            roi_percentage=roi,
            reasoning=f"Replenishment: Ordering {order_qty:.0f} units to maintain service levels.",
            metadata={
                'current_stock': inventory.current_stock,
                'reorder_point': reorder_point,
                'eoq': eoq,
                'estimated_holding_costs': f"${holding_costs:,.2f}"
            }
        )
    
    def _liquidation_decision(
        self,
        inventory: InventoryState,
        reorder_point: float,
        safety_stock: float,
        forecast: ForecastResult
    ) -> Decision:
        """Handle excess inventory liquidation"""
        
        # Check for expiry urgency
        if inventory.days_to_expiry and inventory.days_to_expiry < 30:
            return self._clearance_sale(inventory, urgent=True)
        
        # Check for obsolescence risk
        if inventory.obsolete_risk > 0.8:
            return self._clearance_sale(inventory, urgent=True)
        
        # Standard promotion for excess inventory
        return self._promotion_trigger(inventory, reorder_point, safety_stock)
    
    def _promotion_trigger(
        self,
        inventory: InventoryState,
        reorder_point: float,
        safety_stock: float
    ) -> Decision:
        """Trigger promotional campaign"""
        config = self.decision_config['liquidation']['promotion']
        
        # Calculate optimal discount
        excess_ratio = inventory.current_stock / (reorder_point + safety_stock)
        discount = min(0.20 * excess_ratio, config['max_discount'])
        
        return Decision(
            action=ActionType.PROMOTION_TRIGGER,
            confidence=0.90,
            approval_required=False,
            financial_impact=-inventory.current_stock * inventory.unit_price * discount,
            reasoning=f"Excess inventory detected. Promotional discount recommended.",
            metadata={
                'discount_percentage': discount,
                'channels': config['channels'],
                'duration_days': config['duration_days'],
                'target_clearance_rate': config['target_clearance_rate'],
                'excess_ratio': excess_ratio
            }
        )
    
    def _clearance_sale(self, inventory: InventoryState, urgent: bool = False) -> Decision:
        """Trigger clearance sale"""
        config = self.decision_config['liquidation']['clearance']
        
        # Higher discount for urgent clearance
        discount_range = config['discount_range']
        discount = discount_range[1] if urgent else discount_range[0]
        
        return Decision(
            action=ActionType.CLEARANCE_SALE,
            confidence=0.95,
            approval_required=False,
            financial_impact=-inventory.current_stock * inventory.unit_price * discount,
            reasoning=f"{'URGENT: ' if urgent else ''}Clearance sale recommended.",
            metadata={
                'discount_percentage': discount,
                'urgent': urgent,
                'days_to_expiry': inventory.days_to_expiry,
                'obsolete_risk': inventory.obsolete_risk
            }
        )


if __name__ == "__main__":
    # Test the optimizer
    optimizer = InventoryOptimizer()
    
    # Mock forecast
    forecast = ForecastResult(
        point_estimate=np.array([100, 105, 110, 95, 100] * 6),
        lower_bound=np.array([80, 85, 90, 75, 80] * 6),
        upper_bound=np.array([120, 125, 130, 115, 120] * 6),
        confidence=0.92,
        uncertainty=0.15,
        horizon_days=30
    )
    
    # Mock inventory
    inventory = InventoryState(
        sku_id="SKU-12345",
        current_stock=50,
        unit_cost=10.0,
        unit_price=25.0,
        lead_time_days=14,
        supplier_id="SUPP-001"
    )
    
    # Get decision
    decision = optimizer.optimize(forecast, inventory)
    
    print(f"\n{'='*60}")
    print(f"DECISION: {decision.action.value}")
    print(f"{'='*60}")
    print(f"Quantity: {decision.quantity:.0f}")
    print(f"Supplier: {decision.supplier}")
    print(f"Confidence: {decision.confidence:.2%}")
    print(f"Approval Required: {decision.approval_required}")
    print(f"Financial Impact: ${decision.financial_impact:,.2f}")
    print(f"Reasoning: {decision.reasoning}")
    print(f"\nMetadata: {decision.metadata}")
