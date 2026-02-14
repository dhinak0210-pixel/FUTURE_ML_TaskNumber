"""
Scenario Sandbox Agent
Simulation engine for 'What-If' business scenarios and stress testing.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from loguru import logger
from agents.inventory_optimizer import InventoryOptimizer, ForecastResult, InventoryState, Decision

@dataclass
class ScenarioStressors:
    """Stress testing parameters"""
    demand_multiplier: float = 1.0  # e.g. 2.0 for 2x demand spike
    supply_delay_days: int = 0      # e.g. 14 for 2-week delay
    cost_increase_pct: float = 0.0  # e.g. 0.2 for 20% cost surge
    price_elasticity: float = -0.5  # Demand change per 1% price change

class ScenarioSandbox:
    """
    Simulation Agent for stress testing inventory and financial health
    against market volatility and black swan events.
    """
    
    def __init__(self, optimizer: InventoryOptimizer = None):
        self.optimizer = optimizer or InventoryOptimizer()
        logger.info("Scenario Sandbox initialized")

    def run_stress_test(
        self,
        base_forecast: ForecastResult,
        base_inventory: InventoryState,
        stressors: ScenarioStressors
    ) -> Dict[str, Any]:
        """
        Simulate a business scenario under stress.
        """
        logger.info(f"Running stress test: Demand x{stressors.demand_multiplier}, Delay +{stressors.supply_delay_days}d")
        
        # 1. Apply Stressors to Forecast
        stressed_point = base_forecast.point_estimate * stressors.demand_multiplier
        stressed_forecast = ForecastResult(
            point_estimate=stressed_point,
            lower_bound=base_forecast.lower_bound * stressors.demand_multiplier,
            upper_bound=base_forecast.upper_bound * stressors.demand_multiplier,
            confidence=base_forecast.confidence * 0.9, # Confidence drops under volatility
            uncertainty=base_forecast.uncertainty * 1.5,
            horizon_days=base_forecast.horizon_days
        )
        
        # 2. Apply Stressors to Inventory State
        stressed_inventory = InventoryState(
            sku_id=base_inventory.sku_id,
            current_stock=base_inventory.current_stock,
            unit_cost=base_inventory.unit_cost * (1 + stressors.cost_increase_pct),
            unit_price=base_inventory.unit_price,
            lead_time_days=base_inventory.lead_time_days + stressors.supply_delay_days,
            supplier_id=base_inventory.supplier_id
        )
        
        # 3. Simulate Decision
        base_decision = self.optimizer.optimize(base_forecast, base_inventory)
        stressed_decision = self.optimizer.optimize(stressed_forecast, stressed_inventory)
        
        # 4. Impact Analysis
        cost_variance = stressed_decision.financial_impact - base_decision.financial_impact
        stockout_probability_increase = (stressed_forecast.uncertainty - base_forecast.uncertainty) * 100
        
        return {
            "scenario": {
                "demand_spike": stressors.demand_multiplier,
                "supply_delay": stressors.supply_delay_days,
                "cost_surge": stressors.cost_increase_pct
            },
            "recommendation_change": {
                "original_action": base_decision.action.value,
                "stressed_action": stressed_decision.action.value,
                "original_qty": base_decision.quantity,
                "stressed_qty": stressed_decision.quantity
            },
            "financial_risk": {
                "estimated_extra_cost": float(cost_variance),
                "roi_impact": float(stressed_decision.roi_percentage - base_decision.roi_percentage),
                "stockout_risk_escalation": f"{stockout_probability_increase:.1f}%"
            },
            "resilience_score": self._calculate_resilience_score(base_decision, stressed_decision)
        }

    def _calculate_resilience_score(self, base: Decision, stressed: Decision) -> float:
        """Calculate a Resilience Score (0-100)"""
        if stressed.action == base.action:
            return 95.0 # High resilience, system maintains course
        if "EMERGENCY" in stressed.action.value:
            return 45.0 # Low resilience, stress triggers emergency mode
        return 75.0 # Moderate, system adapts with standard reorders

if __name__ == "__main__":
    # Internal Test
    # ... logic here ...
    pass
