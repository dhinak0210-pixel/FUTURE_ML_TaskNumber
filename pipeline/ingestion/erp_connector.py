"""
ERP Data Connector
Connects to SAP, Oracle, NetSuite, or other ERP systems
"""

import requests
from typing import Dict, List, Optional
import pandas as pd
from datetime import datetime
from loguru import logger
from config import get_settings


class ERPConnector:
    """
    Generic ERP connector for fetching sales, inventory, and creating purchase orders
    
    Supports:
    - SAP
    - Oracle NetSuite
    - Microsoft Dynamics
    - Custom REST APIs
    """
    
    def __init__(self, erp_type: str = None, erp_url: str = None, api_key: str = None):
        settings = get_settings()
        
        self.erp_type = erp_type or getattr(settings, 'erp_system', 'generic')
        self.erp_url = erp_url or getattr(settings, 'erp_api_url', '')
        self.api_key = api_key or getattr(settings, 'erp_api_key', '')
        
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        logger.info(f"Initialized ERP connector for {self.erp_type}")
    
    def fetch_sales_data(
        self, 
        start_date: str, 
        end_date: str,
        sku_ids: Optional[List[str]] = None
    ) -> pd.DataFrame:
        """
        Fetch sales transactions from ERP
        
        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            sku_ids: Optional list of SKU IDs to filter
            
        Returns:
            DataFrame with sales data
        """
        logger.info(f"Fetching sales data from {start_date} to {end_date}")
        
        endpoint = f"{self.erp_url}/api/sales/transactions"
        params = {
            'start_date': start_date,
            'end_date': end_date
        }
        
        if sku_ids:
            params['sku_ids'] = ','.join(sku_ids)
        
        try:
            response = requests.get(endpoint, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            df = pd.DataFrame(data.get('transactions', []))
            
            logger.info(f"Fetched {len(df)} sales records")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch sales data: {e}")
            raise
    
    def fetch_inventory_data(self, location_ids: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Fetch current inventory levels
        
        Args:
            location_ids: Optional list of location IDs to filter
            
        Returns:
            DataFrame with inventory data
        """
        logger.info("Fetching inventory data")
        
        endpoint = f"{self.erp_url}/api/inventory/current"
        params = {}
        
        if location_ids:
            params['location_ids'] = ','.join(location_ids)
        
        try:
            response = requests.get(endpoint, headers=self.headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            df = pd.DataFrame(data.get('inventory', []))
            
            logger.info(f"Fetched inventory for {len(df)} SKUs")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch inventory data: {e}")
            raise
    
    def create_purchase_order(self, order_data: Dict) -> str:
        """
        Create purchase order in ERP
        
        Args:
            order_data: Dictionary with order details
                {
                    'sku_id': str,
                    'quantity': int,
                    'supplier_id': str,
                    'unit_price': float,
                    'delivery_date': str,
                    'notes': str
                }
                
        Returns:
            Purchase order ID
        """
        logger.info(f"Creating purchase order for SKU {order_data.get('sku_id')}")
        
        endpoint = f"{self.erp_url}/api/purchasing/orders"
        
        try:
            response = requests.post(
                endpoint, 
                headers=self.headers, 
                json=order_data,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            po_id = result.get('order_id')
            
            logger.info(f"Purchase order created: {po_id}")
            return po_id
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to create purchase order: {e}")
            raise
    
    def get_supplier_info(self, supplier_id: str) -> Dict:
        """Get supplier information"""
        endpoint = f"{self.erp_url}/api/suppliers/{supplier_id}"
        
        try:
            response = requests.get(endpoint, headers=self.headers, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch supplier info: {e}")
            raise
    
    def update_inventory_level(self, sku_id: str, location_id: str, quantity: int) -> bool:
        """Update inventory level in ERP"""
        endpoint = f"{self.erp_url}/api/inventory/update"
        
        payload = {
            'sku_id': sku_id,
            'location_id': location_id,
            'quantity': quantity,
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            response = requests.post(endpoint, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            logger.info(f"Updated inventory for {sku_id}: {quantity} units")
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to update inventory: {e}")
            return False


# Example usage
if __name__ == "__main__":
    # Initialize connector
    erp = ERPConnector()
    
    # Fetch sales data
    sales_df = erp.fetch_sales_data('2024-01-01', '2024-12-31')
    print(f"Fetched {len(sales_df)} sales records")
    
    # Fetch inventory
    inventory_df = erp.fetch_inventory_data()
    print(f"Current inventory: {len(inventory_df)} SKUs")
    
    # Create purchase order (example)
    # po_data = {
    #     'sku_id': 'SKU-001',
    #     'quantity': 100,
    #     'supplier_id': 'SUPP-A',
    #     'unit_price': 10.0,
    #     'delivery_date': '2024-03-01',
    #     'notes': 'Standard replenishment'
    # }
    # po_id = erp.create_purchase_order(po_data)
    # print(f"Created PO: {po_id}")
