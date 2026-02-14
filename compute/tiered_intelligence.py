"""
Tiered Intelligence Engine
Right-size compute to problem complexity.
Simple problems → Simple models.
Complex problems → Full ensemble.
"""

from typing import Dict, Any, List
from loguru import logger
import numpy as np

class TieredIntelligenceEngine:
    """
    Decides between Excel-tier, Light, Standard, or Full GPU Compute
    based on product characteristics and uncertainty.
    """
    
    COMPLEXITY_TIERS = {
        'tier_1_excel': {'cost': 0.0001, 'model': 'Naive Seasonal', 'latency': 50},
        'tier_2_light': {'cost': 0.001, 'model': 'Prophet + LightGBM', 'latency': 150},
        'tier_3_standard': {'cost': 0.005, 'model': 'Standard Ensemble', 'latency': 300},
        'tier_4_full': {'cost': 0.02, 'model': 'Deep Vision + NLP + Ensemble', 'latency': 800}
    }
    
    def route_intelligently(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Auto-select tier based on problem complexity.
        """
        complexity_score = self._assess_complexity(request)
        
        if complexity_score < 0.3:
            tier = 'tier_1_excel'
        elif complexity_score < 0.6:
            tier = 'tier_2_light'
        elif complexity_score < 0.85:
            tier = 'tier_3_standard'
        else:
            tier = 'tier_4_full'
            
        config = self.COMPLEXITY_TIERS[tier]
        logger.info(f"COMPUTE ROUTER: Selected {tier} (Score: {complexity_score:.2f})")
        
        return {
            'selected_tier': tier,
            'config': config,
            'reasoning': f"Complexity score {complexity_score:.2f} maps to {tier}",
            'estimated_savings': self._calculate_savings(tier)
        }

    def _assess_complexity(self, request: Dict) -> float:
        """Multi-factor complexity assessment"""
        # Factors: product novelty, volatility, social velocity
        factors = [
            request.get('volatility', 0.5),
            request.get('social_velocity', 0.0) / 10.0, # Normalizing
            request.get('is_new_product', False) * 1.0
        ]
        return min(max(np.mean(factors), 0.1), 0.99)

    def _calculate_savings(self, tier: str) -> str:
        base_cost = self.COMPLEXITY_TIERS['tier_4_full']['cost']
        selected_cost = self.COMPLEXITY_TIERS[tier]['cost']
        return f"{((base_cost - selected_cost) / base_cost):.0%} vs Full Compute"
