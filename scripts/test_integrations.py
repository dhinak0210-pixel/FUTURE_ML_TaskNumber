"""
Integration Test Script
Demonstrates usage of ERP and POS connectors
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pipeline.ingestion.erp_connector import ERPConnector
from pipeline.ingestion.pos_connector import POSConnector
from loguru import logger

# Disable logger output to file for this test to keep it clean
logger.remove()
logger.add(sys.stdout, format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>")

def test_erp_integration():
    logger.info("--- Testing ERP Integration ---")
    try:
        erp = ERPConnector()
        logger.info(f"Initialized ERP Connector (Type: {erp.erp_type}, URL: {erp.erp_url})")
        
        # This will likely fail if URL is not configured
        if not erp.erp_url:
            logger.warning("ERP_API_URL not configured in .env. Skipping real request.")
            return
            
        logger.info("Attempting to fetch sales data...")
        sales = erp.fetch_sales_data('2022-01-01', '2024-12-31')
        logger.success(f"Successfully fetched {len(sales)} sales records from ERP")
        print(sales.head())
        
    except Exception as e:
        logger.error(f"ERP Integration test failed: {e}")
        logger.info("Note: This is expected if the ERP_API_URL and ERP_API_KEY are not yet configured in .env")

def test_pos_integration():
    logger.info("\n--- Testing POS Integration ---")
    try:
        pos = POSConnector(pos_type='square')
        logger.info(f"Initialized POS Connector (Type: {pos.pos_type}, URL: {pos.base_url})")
        
        # Check if access token exists
        if not pos.access_token:
             logger.warning("POS_ACCESS_TOKEN not configured in .env. Skipping real request.")
             return
             
        logger.info("Attempting to fetch Square transactions...")
        transactions = pos.fetch_transactions('2024-01-01', '2024-12-31')
        logger.success(f"Successfully fetched {len(transactions)} transactions from POS")
        print(transactions.head())
        
    except Exception as e:
        logger.error(f"POS Integration test failed: {e}")
        logger.info("Note: This is expected if the POS_ACCESS_TOKEN is not yet configured in .env")

if __name__ == "__main__":
    test_erp_integration()
    test_pos_integration()
    
    print("\n" + "="*60)
    print("INTEGRATION DEMO COMPLETE")
    print("="*60)
    print("To make these connectors work with real data:")
    print("1. Update the .env file with your actual ERP/POS credentials.")
    print("2. Ensure your ERP/POS system's API endpoints match the ones in the connectors.")
    print("3. Check the logs in logs/application.log for detailed error reporting.")
    print("="*60)
