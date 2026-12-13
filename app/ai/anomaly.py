"""
anomaly.py — Anomaly Detection Module (Part 3).

Uses IsolationForest to detect sudden traffic spikes on an individual IP basis.
Input: User features (bps, pps)
Output: boolean flag indicating if the traffic is anomalous.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from typing import List
from app.features.engineer import UserFeatures

class TrafficAnomalyDetector:
    def __init__(self):
        self.model = IsolationForest(contamination=0.05, random_state=42)
        self.is_trained = False
        self.history_buffer = []
        self.MAX_HISTORY = 1000
        self._pretrain_model()

    def _pretrain_model(self):
        """
        Pre-warm the isolation forest model with normal generic traffic patterns
        so it doesn't immediately flag everything as an anomaly on boot.
        """
        X_mock = []
        for _ in range(200):
            bps = np.random.uniform(500, 100000)
            pps = np.random.uniform(10, 500)
            X_mock.append([bps, pps])
            
        df = pd.DataFrame(X_mock, columns=["bps", "pps"])
        self.model.fit(df)
        self.is_trained = True
        
    def _update_model_if_needed(self):
        """
        Periodically refit the model on actual network history to adapt 
        to dynamic pattern changes.
        """
        if len(self.history_buffer) >= 50:
            df = pd.DataFrame(self.history_buffer, columns=["bps", "pps"])
            self.model.fit(df)

    def detect_and_update(self, users: List[UserFeatures]) -> None:
        """
        Flags each user with an 'is_anomaly' boolean directly on the object.
        Also uses their traffic to train future predictions.
        """
        if not users:
            return
        batch = []
        for u in users:
            batch.append([u.bps, u.pps])
            self.history_buffer.append([u.bps, u.pps])

        if len(self.history_buffer) > self.MAX_HISTORY:
            self.history_buffer = self.history_buffer[-self.MAX_HISTORY:]
        df = pd.DataFrame(batch, columns=["bps", "pps"])
        predictions = self.model.predict(df)
        for idx, u in enumerate(users):
            u.is_anomaly = bool(predictions[idx] == -1)

        if len(self.history_buffer) % 100 == 0:
            self._update_model_if_needed()

anomaly_detector = TrafficAnomalyDetector()
