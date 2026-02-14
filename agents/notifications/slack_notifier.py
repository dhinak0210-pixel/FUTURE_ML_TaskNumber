"""
Slack Notification System
Send alerts and notifications to Slack channels
"""

import requests
from typing import Dict, Optional
from datetime import datetime
from loguru import logger
from config import get_settings


class SlackNotifier:
    """
    Slack notification system for alerts and updates
    
    Supports:
    - Critical alerts (stockouts, system failures)
    - Warning notifications (low inventory, drift detection)
    - Info messages (successful actions, daily summaries)
    - Success confirmations (PO created, model trained)
    """
    
    def __init__(self, webhook_url: str = None):
        settings = get_settings()
        self.webhook_url = webhook_url or getattr(settings, 'slack_webhook_url', '')
        
        if not self.webhook_url:
            logger.warning("Slack webhook URL not configured")
        else:
            logger.info("Slack notifier initialized")
    
    def send_alert(
        self, 
        message: str, 
        severity: str = "info",
        title: Optional[str] = None,
        fields: Optional[Dict] = None
    ) -> bool:
        """
        Send alert to Slack
        
        Args:
            message: Alert message
            severity: One of: critical, warning, info, success
            title: Optional title for the alert
            fields: Optional dictionary of additional fields
            
        Returns:
            True if sent successfully
        """
        if not self.webhook_url:
            logger.warning("Cannot send Slack alert: webhook URL not configured")
            return False
        
        # Color coding
        colors = {
            "critical": "#FF0000",  # Red
            "warning": "#FFA500",   # Orange
            "info": "#0000FF",      # Blue
            "success": "#00FF00"    # Green
        }
        
        # Emoji icons
        icons = {
            "critical": "🚨",
            "warning": "⚠️",
            "info": "ℹ️",
            "success": "✅"
        }
        
        # Build attachment
        attachment = {
            "color": colors.get(severity, "#0000FF"),
            "title": f"{icons.get(severity, '')} {title or severity.upper()}",
            "text": message,
            "footer": "Luxury Demand Forecasting System",
            "ts": int(datetime.now().timestamp())
        }
        
        # Add fields if provided
        if fields:
            attachment["fields"] = [
                {"title": key, "value": str(value), "short": True}
                for key, value in fields.items()
            ]
        
        payload = {
            "attachments": [attachment]
        }
        
        try:
            response = requests.post(self.webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"Slack alert sent: {severity} - {message[:50]}...")
            return True
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False
    
    def send_stockout_alert(self, sku_id: str, current_stock: int, reorder_point: int):
        """Send stockout alert"""
        return self.send_alert(
            message=f"SKU {sku_id} is below reorder point!",
            severity="critical",
            title="STOCKOUT RISK",
            fields={
                "SKU": sku_id,
                "Current Stock": f"{current_stock} units",
                "Reorder Point": f"{reorder_point} units",
                "Action": "Emergency procurement recommended"
            }
        )
    
    def send_po_created_alert(self, po_id: str, sku_id: str, quantity: int, supplier: str):
        """Send purchase order created notification"""
        return self.send_alert(
            message=f"Purchase order {po_id} created successfully",
            severity="success",
            title="Purchase Order Created",
            fields={
                "PO ID": po_id,
                "SKU": sku_id,
                "Quantity": f"{quantity} units",
                "Supplier": supplier
            }
        )
    
    def send_drift_alert(self, metric: str, current_value: float, threshold: float):
        """Send model drift alert"""
        return self.send_alert(
            message=f"Model drift detected in {metric}",
            severity="warning",
            title="Model Drift Detected",
            fields={
                "Metric": metric,
                "Current Value": f"{current_value:.4f}",
                "Threshold": f"{threshold:.4f}",
                "Action": "Model retraining recommended"
            }
        )
    
    def send_daily_summary(self, summary: Dict):
        """Send daily business summary"""
        message = "Daily Business Summary\n\n"
        for key, value in summary.items():
            message += f"• {key}: {value}\n"
        
        return self.send_alert(
            message=message,
            severity="info",
            title="Daily Summary"
        )


# Example usage
if __name__ == "__main__":
    notifier = SlackNotifier()
    
    # Test alerts
    notifier.send_alert("System started successfully", severity="success")
    
    notifier.send_stockout_alert(
        sku_id="SKU-001",
        current_stock=10,
        reorder_point=100
    )
    
    notifier.send_po_created_alert(
        po_id="PO-12345",
        sku_id="SKU-001",
        quantity=500,
        supplier="Premium Supplier A"
    )
