"""
POS Data Connector
Connects to Point of Sale systems (Square, Shopify, Clover, etc.)
"""

import requests
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from loguru import logger
from config import get_settings


class POSConnector:
    """
    Generic POS connector for fetching transaction data
    
    Supports:
    - Square
    - Shopify
    - Clover
    - Toast
    - Custom POS systems
    """
    
    def __init__(self, pos_type: str = None, access_token: str = None):
        settings = get_settings()
        
        self.pos_type = pos_type or getattr(settings, 'pos_system', 'square')
        self.access_token = access_token or getattr(settings, 'pos_access_token', '')
        
        # Configure base URL based on POS type
        if self.pos_type == 'square':
            self.base_url = 'https://connect.squareup.com/v2'
        elif self.pos_type == 'shopify':
            store_name = getattr(settings, 'shopify_store_name', 'your-store')
            self.base_url = f'https://{store_name}.myshopify.com/admin/api/2024-01'
        elif self.pos_type == 'clover':
            self.base_url = 'https://api.clover.com/v3'
        else:
            self.base_url = getattr(settings, 'pos_api_url', '')
        
        logger.info(f"Initialized POS connector for {self.pos_type}")
    
    def fetch_transactions(
        self, 
        start_date: str, 
        end_date: str,
        location_id: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Fetch POS transactions
        
        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            location_id: Optional location ID
            
        Returns:
            DataFrame with transaction data
        """
        logger.info(f"Fetching {self.pos_type} transactions from {start_date} to {end_date}")
        
        if self.pos_type == 'square':
            return self._fetch_square_transactions(start_date, end_date, location_id)
        elif self.pos_type == 'shopify':
            return self._fetch_shopify_orders(start_date, end_date)
        elif self.pos_type == 'clover':
            return self._fetch_clover_orders(start_date, end_date)
        else:
            return self._fetch_generic_transactions(start_date, end_date)
    
    def _fetch_square_transactions(
        self, 
        start_date: str, 
        end_date: str,
        location_id: Optional[str] = None
    ) -> pd.DataFrame:
        """Fetch from Square POS"""
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'Square-Version': '2024-01-18'
        }
        
        endpoint = f"{self.base_url}/payments"
        
        # Convert dates to RFC 3339 format
        start_datetime = f"{start_date}T00:00:00Z"
        end_datetime = f"{end_date}T23:59:59Z"
        
        params = {
            'begin_time': start_datetime,
            'end_time': end_datetime,
            'limit': 100
        }
        
        if location_id:
            params['location_id'] = location_id
        
        all_payments = []
        cursor = None
        
        try:
            while True:
                if cursor:
                    params['cursor'] = cursor
                
                response = requests.get(endpoint, headers=headers, params=params, timeout=30)
                response.raise_for_status()
                
                data = response.json()
                payments = data.get('payments', [])
                all_payments.extend(payments)
                
                cursor = data.get('cursor')
                if not cursor:
                    break
            
            df = pd.DataFrame(all_payments)
            logger.info(f"Fetched {len(df)} Square transactions")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch Square transactions: {e}")
            raise
    
    def _fetch_shopify_orders(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Fetch from Shopify"""
        headers = {
            'X-Shopify-Access-Token': self.access_token,
            'Content-Type': 'application/json'
        }
        
        endpoint = f"{self.base_url}/orders.json"
        
        params = {
            'created_at_min': f"{start_date}T00:00:00Z",
            'created_at_max': f"{end_date}T23:59:59Z",
            'status': 'any',
            'limit': 250
        }
        
        all_orders = []
        
        try:
            while True:
                response = requests.get(endpoint, headers=headers, params=params, timeout=30)
                response.raise_for_status()
                
                data = response.json()
                orders = data.get('orders', [])
                
                if not orders:
                    break
                
                all_orders.extend(orders)
                
                # Check for pagination
                link_header = response.headers.get('Link', '')
                if 'rel="next"' not in link_header:
                    break
                
                # Extract next page URL
                # Simplified - in production, parse the Link header properly
                params['page_info'] = 'next_page_token'
            
            df = pd.DataFrame(all_orders)
            logger.info(f"Fetched {len(df)} Shopify orders")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch Shopify orders: {e}")
            raise
    
    def _fetch_clover_orders(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Fetch from Clover POS"""
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        endpoint = f"{self.base_url}/merchants/{{merchant_id}}/orders"
        
        # Convert to milliseconds timestamp
        start_ts = int(datetime.strptime(start_date, '%Y-%m-%d').timestamp() * 1000)
        end_ts = int(datetime.strptime(end_date, '%Y-%m-%d').timestamp() * 1000)
        
        params = {
            'filter': f'createdTime>={start_ts},createdTime<={end_ts}',
            'limit': 100
        }
        
        try:
            response = requests.get(endpoint, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            orders = data.get('elements', [])
            
            df = pd.DataFrame(orders)
            logger.info(f"Fetched {len(df)} Clover orders")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch Clover orders: {e}")
            raise
    
    def _fetch_generic_transactions(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Fetch from generic POS API"""
        headers = {
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        }
        
        endpoint = f"{self.base_url}/transactions"
        params = {
            'start_date': start_date,
            'end_date': end_date
        }
        
        try:
            response = requests.get(endpoint, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            df = pd.DataFrame(data.get('transactions', []))
            
            logger.info(f"Fetched {len(df)} transactions")
            return df
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch transactions: {e}")
            raise
    
    def normalize_transactions(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Normalize transaction data to standard format
        
        Returns DataFrame with columns:
        - date
        - transaction_id
        - sku_id
        - quantity
        - unit_price
        - total_amount
        - location_id
        """
        # Implementation depends on POS type
        # This is a template - customize based on your POS data structure
        
        normalized = pd.DataFrame()
        
        if self.pos_type == 'square':
            # Square-specific normalization
            pass
        elif self.pos_type == 'shopify':
            # Shopify-specific normalization
            pass
        
        return normalized


# Example usage
if __name__ == "__main__":
    # Initialize connector
    pos = POSConnector(pos_type='square')
    
    # Fetch transactions
    transactions_df = pos.fetch_transactions('2024-01-01', '2024-12-31')
    print(f"Fetched {len(transactions_df)} transactions")
    
    # Save to file
    transactions_df.to_csv('data/raw/pos_transactions.csv', index=False)
    print("Transactions saved to data/raw/pos_transactions.csv")
