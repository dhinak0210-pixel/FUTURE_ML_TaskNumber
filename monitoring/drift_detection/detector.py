"""
Drift Detection Engine
Detects data and prediction drift using Evidently AI or statistical tests
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List
from loguru import logger
from scipy import stats

from agents.notifications.slack_notifier import SlackNotifier

class DriftDetector:
    def __init__(self, threshold: float = 0.05, slack_notifier: SlackNotifier = None):
        self.threshold = threshold
        self.slack_notifier = slack_notifier or SlackNotifier()
        logger.info(f"Drift detector initialized with threshold: {self.threshold}")

    def detect_data_drift(self, reference_df: pd.DataFrame, current_df: pd.DataFrame) -> Dict[str, Any]:
        """
        Detect feature drift using the Kolmogorov-Smirnov test (numerical)
        """
        logger.info("Detecting data drift...")
        drift_results = {}
        
        # Get numerical columns
        num_cols = reference_df.select_dtypes(include=[np.number]).columns
        
        for col in num_cols:
            if col in current_df.columns:
                # Perform KS test
                ks_stat, p_value = stats.ks_2samp(reference_df[col], current_df[col])
                
                drift_detected = p_value < self.threshold
                drift_results[col] = {
                    "drift_detected": drift_detected,
                    "p_value": float(p_value),
                    "ks_stat": float(ks_stat)
                }
                
                if drift_detected:
                    logger.warning(f"🚨 DRIFT DETECTED in feature: {col} (p-value: {p_value:.4f})")
                    if self.slack_notifier:
                        self.slack_notifier.send_drift_alert(
                            metric=f"Feature: {col}",
                            current_value=p_value,
                            threshold=self.threshold
                        )
        
        return drift_results

    def detect_prediction_drift(self, reference_preds: np.ndarray, current_preds: np.ndarray) -> Dict[str, Any]:
        """
        Detect drift in model predictions
        """
        ks_stat, p_value = stats.ks_2samp(reference_preds, current_preds)
        drift_detected = p_value < self.threshold
        
        if drift_detected:
            logger.warning(f"🚨 PREDICTION DRIFT DETECTED! (p-value: {p_value:.4f})")
            if self.slack_notifier:
                self.slack_notifier.send_drift_alert(
                    metric="Model Predictions",
                    current_value=p_value,
                    threshold=self.threshold
                )
            
        return {
            "drift_detected": drift_detected,
            "p_value": float(p_value),
            "ks_stat": float(ks_stat)
        }

if __name__ == "__main__":
    # Test
    ref = pd.DataFrame({"sales": np.random.normal(100, 10, 1000)})
    curr = pd.DataFrame({"sales": np.random.normal(110, 15, 1000)}) # Modified distribution
    
    detector = DriftDetector()
    results = detector.detect_data_drift(ref, curr)
    print(results)
