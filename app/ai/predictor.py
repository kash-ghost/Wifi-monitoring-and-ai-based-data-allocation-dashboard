"""
predictor.py — AI Congestion Predictor (Part 3).

Input features:
  - active_users
  - total_mbps
  - avg_bps_per_user
  - time_of_day

Output:
  - congestion_level: "Low" | "Medium" | "High"

Model: Random Forest Classifier (scikit-learn)
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from app.features.engineer import NetworkFeatures

class CongestionPredictor:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=50, random_state=42)
        self.is_trained = False
        self._pretrain_model()

    def _pretrain_model(self):
        """
        Since we have no historical database at startup, we synthesize
        a small bootstrap dataset reflecting logical congestion rules.
        """
        X_mock = []
        y_mock = []

        for _ in range(50):
            X_mock.append([np.random.randint(1, 10), np.random.uniform(0.1, 10), np.random.uniform(100, 5000), np.random.randint(0, 7)])
            y_mock.append("Low")

        for _ in range(50):
            X_mock.append([np.random.randint(10, 25), np.random.uniform(10, 30), np.random.uniform(2000, 15000), np.random.randint(8, 17)])
            y_mock.append("Medium")

        for _ in range(50):
            X_mock.append([np.random.randint(25, 60), np.random.uniform(30, 50), np.random.uniform(10000, 50000), np.random.randint(18, 23)])
            y_mock.append("High")

        df = pd.DataFrame(X_mock, columns=["active_users", "total_mbps", "avg_bps_per_user", "time_of_day"])
        self.model.fit(df, y_mock)
        self.is_trained = True

    def predict(self, features: NetworkFeatures) -> str:
        if not self.is_trained:
            return "Unknown"
        
        X_input = pd.DataFrame([[
            features.active_users,
            features.total_mbps,
            features.avg_bps_per_user,
            features.time_of_day
        ]], columns=["active_users", "total_mbps", "avg_bps_per_user", "time_of_day"])

        prediction = self.model.predict(X_input)
        return prediction[0]

predictor = CongestionPredictor()
