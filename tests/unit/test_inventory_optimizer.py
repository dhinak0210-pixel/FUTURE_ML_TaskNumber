"""
Test Suite for Inventory Optimizer
"""

import pytest
import numpy as np
from agents.inventory_optimizer import (
    InventoryOptimizer,
    ForecastResult,
    InventoryState,
    ActionType
)


@pytest.fixture
def optimizer():
    """Create optimizer instance"""
    return InventoryOptimizer()


@pytest.fixture
def sample_forecast():
    """Create sample forecast"""
    return ForecastResult(
        point_estimate=np.array([100] * 30),
        lower_bound=np.array([80] * 30),
        upper_bound=np.array([120] * 30),
        confidence=0.90,
        uncertainty=0.15,
        horizon_days=30
    )


@pytest.fixture
def sample_inventory():
    """Create sample inventory state"""
    return InventoryState(
        sku_id="TEST-SKU",
        current_stock=200,
        unit_cost=10.0,
        unit_price=25.0,
        lead_time_days=14,
        supplier_id="TEST-SUPPLIER"
    )


class TestInventoryOptimizer:
    """Test inventory optimizer"""
    
    def test_safety_stock_calculation(self, optimizer, sample_forecast):
        """Test safety stock calculation"""
        safety_stock = optimizer.calculate_dynamic_safety_stock(
            sample_forecast,
            lead_time_days=14,
            service_level=0.95
        )
        
        assert safety_stock > 0
        assert isinstance(safety_stock, float)
    
    def test_reorder_point_calculation(self, optimizer, sample_forecast):
        """Test reorder point calculation"""
        safety_stock = 100
        reorder_point = optimizer.calculate_reorder_point(
            sample_forecast,
            lead_time_days=14,
            safety_stock=safety_stock
        )
        
        assert reorder_point > safety_stock
        assert isinstance(reorder_point, float)
    
    def test_eoq_calculation(self, optimizer):
        """Test EOQ calculation"""
        eoq = optimizer.calculate_eoq(
            annual_demand=36500,  # 100 per day
            unit_cost=10.0
        )
        
        assert eoq > 0
        assert isinstance(eoq, float)
    
    def test_emergency_procurement_decision(self, optimizer, sample_forecast):
        """Test emergency procurement scenario"""
        # Very low stock
        inventory = InventoryState(
            sku_id="TEST-SKU",
            current_stock=10,  # Very low
            unit_cost=10.0,
            unit_price=25.0,
            lead_time_days=14,
            supplier_id="TEST-SUPPLIER"
        )
        
        decision = optimizer.optimize(sample_forecast, inventory)
        
        assert decision.action == ActionType.EMERGENCY_PROCUREMENT
        assert decision.approval_required == True
        assert decision.quantity > 0
    
    def test_standard_procurement_decision(self, optimizer, sample_forecast):
        """Test standard procurement scenario"""
        # Low stock but not critical
        inventory = InventoryState(
            sku_id="TEST-SKU",
            current_stock=150,
            unit_cost=10.0,
            unit_price=25.0,
            lead_time_days=14,
            supplier_id="TEST-SUPPLIER"
        )
        
        decision = optimizer.optimize(sample_forecast, inventory)
        
        # Should be either standard PO or no action
        assert decision.action in [ActionType.STANDARD_PO, ActionType.NO_ACTION]
    
    def test_excess_inventory_decision(self, optimizer, sample_forecast):
        """Test excess inventory scenario"""
        # Very high stock
        inventory = InventoryState(
            sku_id="TEST-SKU",
            current_stock=2000,  # Excess
            unit_cost=10.0,
            unit_price=25.0,
            lead_time_days=14,
            supplier_id="TEST-SUPPLIER"
        )
        
        decision = optimizer.optimize(sample_forecast, inventory)
        
        # Should recommend liquidation action
        assert decision.action in [
            ActionType.PROMOTION_TRIGGER,
            ActionType.CLEARANCE_SALE,
            ActionType.NO_ACTION
        ]
    
    def test_margin_calculation(self):
        """Test margin calculation"""
        inventory = InventoryState(
            sku_id="TEST-SKU",
            current_stock=100,
            unit_cost=10.0,
            unit_price=25.0,
            lead_time_days=14,
            supplier_id="TEST-SUPPLIER"
        )
        
        expected_margin = (25.0 - 10.0) / 25.0
        assert abs(inventory.margin - expected_margin) < 0.001


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
