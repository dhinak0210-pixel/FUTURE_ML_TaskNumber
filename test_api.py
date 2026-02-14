#!/usr/bin/env python3
"""
API Testing Script
Tests all endpoints of the Luxury Demand Forecasting API
"""

import requests
import json
from datetime import datetime
from typing import Dict, Any

# API Base URL
BASE_URL = "http://localhost:8000"

# Colors for output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    END = '\033[0m'

def print_success(msg: str):
    print(f"{Colors.GREEN}✓ {msg}{Colors.END}")

def print_error(msg: str):
    print(f"{Colors.RED}✗ {msg}{Colors.END}")

def print_info(msg: str):
    print(f"{Colors.BLUE}ℹ {msg}{Colors.END}")

def print_section(msg: str):
    print(f"\n{Colors.YELLOW}{'='*60}")
    print(f"{msg}")
    print(f"{'='*60}{Colors.END}\n")


def test_root():
    """Test root endpoint"""
    print_section("TEST 1: Root Endpoint")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            data = response.json()
            print_success(f"Root endpoint accessible")
            print_info(f"Service: {data.get('service')}")
            print_info(f"Version: {data.get('version')}")
            print_info(f"Status: {data.get('status')}")
            return True
        else:
            print_error(f"Failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Connection failed: {e}")
        print_info("Make sure the API is running: docker-compose up -d")
        return False


def test_health():
    """Test health endpoint"""
    print_section("TEST 2: Health Check")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            data = response.json()
            print_success("Health check passed")
            print_info(f"Overall Status: {data.get('status')}")
            
            # Check models
            models = data.get('models', [])
            for model in models:
                status = model.get('status')
                name = model.get('model_name')
                if status == 'healthy':
                    print_success(f"Model '{name}': {status}")
                else:
                    print_error(f"Model '{name}': {status}")
            
            # Check data freshness
            freshness = data.get('data_freshness', [])
            for source in freshness:
                is_stale = source.get('is_stale')
                source_name = source.get('source')
                if not is_stale:
                    print_success(f"Data '{source_name}': Fresh")
                else:
                    print_error(f"Data '{source_name}': Stale")
            
            return True
        else:
            print_error(f"Failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Health check failed: {e}")
        return False


def test_intelligent_forecast():
    """Test intelligent forecast endpoint"""
    print_section("TEST 3: Intelligent Forecast")
    
    payload = {
        "forecast": {
            "sku_id": "TEST-SKU-001",
            "store_id": "STORE-NYC-001",
            "horizon_days": 30,
            "confidence_threshold": 0.85,
            "include_features": False
        },
        "inventory": {
            "sku_id": "TEST-SKU-001",
            "current_stock": 150,
            "unit_cost": 10.0,
            "unit_price": 25.0,
            "lead_time_days": 14,
            "supplier_id": "SUPPLIER-A",
            "days_to_expiry": None,
            "obsolete_risk": 0.0
        },
        "service_level": 0.95,
        "auto_execute": False
    }
    
    try:
        print_info("Sending forecast request...")
        response = requests.post(
            f"{BASE_URL}/predict",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Forecast generated successfully")
            
            # Forecast details
            forecast = data.get('forecast', {})
            print_info(f"Forecast Horizon: {forecast.get('horizon_days')} days")
            print_info(f"Confidence: {forecast.get('confidence', 0):.1%}")
            print_info(f"Uncertainty: {forecast.get('uncertainty', 0):.1%}")
            
            # Action recommendation
            action = data.get('recommended_action', {})
            print_info(f"Recommended Action: {action.get('action')}")
            print_info(f"Quantity: {action.get('quantity', 0):.0f} units")
            print_info(f"Financial Impact: ${action.get('financial_impact', 0):,.2f}")
            print_info(f"Approval Required: {action.get('approval_required')}")
            
            # Inventory metrics
            metrics = data.get('inventory_metrics', {})
            print_info(f"Safety Stock: {metrics.get('safety_stock', 0):.0f} units")
            print_info(f"Reorder Point: {metrics.get('reorder_point', 0):.0f} units")
            print_info(f"Days of Supply: {metrics.get('days_of_supply', 0):.1f} days")
            
            # Risk assessment
            risk = data.get('risk_assessment', {})
            print_info(f"Stockout Risk: {risk.get('stockout_risk')}")
            print_info(f"Excess Risk: {risk.get('excess_risk')}")
            
            return True
        else:
            print_error(f"Failed with status {response.status_code}")
            print_error(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print_error(f"Forecast request failed: {e}")
        return False


def test_business_summary():
    """Test business summary endpoint"""
    print_section("TEST 4: Business Summary")
    try:
        response = requests.get(f"{BASE_URL}/business-summary")
        if response.status_code == 200:
            data = response.json()
            print_success("Business summary retrieved")
            
            # Forecast summary
            forecast_summary = data.get('forecast_summary', {})
            print_info("Forecast Summary:")
            for key, value in forecast_summary.items():
                print(f"  • {key}: {value}")
            
            # Inventory actions
            inventory_actions = data.get('inventory_actions', {})
            print_info("\nInventory Actions:")
            for key, value in inventory_actions.items():
                print(f"  • {key}: {value}")
            
            # Performance metrics
            performance = data.get('performance_metrics', {})
            print_info("\nPerformance Metrics:")
            for key, value in performance.items():
                if isinstance(value, float):
                    print(f"  • {key}: {value:.2%}" if value < 1 else f"  • {key}: {value:.2f}")
                else:
                    print(f"  • {key}: {value}")
            
            return True
        else:
            print_error(f"Failed with status {response.status_code}")
            return False
    except Exception as e:
        print_error(f"Business summary failed: {e}")
        return False


def test_feedback():
    """Test feedback endpoint"""
    print_section("TEST 5: Feedback Loop")
    
    payload = {
        "execution_id": "test-exec-12345",
        "actual_demand": [100, 105, 98, 102, 110],
        "action_taken": "STANDARD_PO",
        "outcome": "success",
        "actual_financial_impact": 15000.0,
        "notes": "Test feedback submission"
    }
    
    try:
        print_info("Submitting feedback...")
        response = requests.post(
            f"{BASE_URL}/feedback",
            json=payload,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print_success("Feedback submitted successfully")
            print_info(f"Status: {data.get('status')}")
            print_info(f"Message: {data.get('message')}")
            return True
        else:
            print_error(f"Failed with status {response.status_code}")
            return False
            
    except Exception as e:
        print_error(f"Feedback submission failed: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("🧪 LUXURY DEMAND FORECASTING API - TEST SUITE")
    print("="*60)
    
    results = []
    
    # Run tests
    results.append(("Root Endpoint", test_root()))
    results.append(("Health Check", test_health()))
    results.append(("Intelligent Forecast", test_intelligent_forecast()))
    results.append(("Business Summary", test_business_summary()))
    results.append(("Feedback Loop", test_feedback()))
    
    # Summary
    print_section("TEST SUMMARY")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        if result:
            print_success(f"{test_name}")
        else:
            print_error(f"{test_name}")
    
    print(f"\n{Colors.BLUE}{'='*60}")
    if passed == total:
        print(f"{Colors.GREEN}✓ ALL TESTS PASSED ({passed}/{total}){Colors.END}")
    else:
        print(f"{Colors.YELLOW}⚠ SOME TESTS FAILED ({passed}/{total}){Colors.END}")
    print(f"{Colors.BLUE}{'='*60}{Colors.END}\n")
    
    if passed < total:
        print_info("Troubleshooting:")
        print("  1. Ensure API is running: docker-compose up -d")
        print("  2. Check logs: docker-compose logs -f api")
        print("  3. Verify health: curl http://localhost:8000/health")
    else:
        print_info("Next Steps:")
        print("  1. Open http://localhost:8000/docs for interactive API docs")
        print("  2. View Grafana dashboards: http://localhost:3000")
        print("  3. Check MLflow experiments: http://localhost:5000")


if __name__ == "__main__":
    main()
