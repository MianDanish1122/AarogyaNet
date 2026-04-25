"""
Prediction Agent
================
Agent 2: Predicts bed availability, patient load, and emergency rush.
"""

import numpy as np
import pandas as pd
from config import AVERAGE_OCCUPANCY_RATE


class PredictionAgent:
    """📈 Prediction Agent — Statistical prediction engine."""

    def __init__(self):
        self.name = "PredictionAgent"
        self.report = {"facilities_predicted": 0, "high_load": 0, "rush_zones": 0}

    def run(self, df):
        print(f"[{self.name}] Running predictions on {len(df)} facilities...")
        df = df.copy()
        df = self._predict_beds(df)
        df = self._predict_load(df)
        df = self._predict_rush(df)
        df = self._availability_score(df)
        self.report["facilities_predicted"] = len(df)
        self.report["high_load"] = int((df["predicted_load_level"] == "high").sum())
        self.report["rush_zones"] = int((df["emergency_rush_prob"] > 0.7).sum())
        print(f"[{self.name}] Done. {self.report['high_load']} high-load facilities.")
        return df, self.report

    def _predict_beds(self, df):
        rates = []
        for _, row in df.iterrows():
            r = AVERAGE_OCCUPANCY_RATE
            ft = str(row.get("facilityTypeId", "clinic")).lower()
            if ft in ["hospital", "district_hospital", "medical_college"]:
                r += 0.08
            elif ft in ["clinic", "dentist"]:
                r -= 0.15
            st = str(row.get("state_normalized", "")).lower()
            if st in ["uttar pradesh", "bihar", "madhya pradesh", "rajasthan", "jharkhand"]:
                r += 0.10
            d = row.get("numberDoctors", 1)
            if pd.notna(d) and 0 < d < 3:
                r += 0.05
            r = np.clip(r + np.random.normal(0, 0.05), 0.2, 0.98)
            rates.append(r)
        df["predicted_occupancy_rate"] = rates
        df["predicted_beds_total"] = df["capacity"].fillna(5).astype(int)
        df["predicted_beds_occupied"] = (df["predicted_beds_total"] * df["predicted_occupancy_rate"]).round().astype(int)
        df["predicted_beds_free"] = (df["predicted_beds_total"] - df["predicted_beds_occupied"]).clip(lower=0)
        return df

    def _predict_load(self, df):
        loads, levels = [], []
        base_map = {"hospital": 200, "clinic": 30, "dentist": 15, "pharmacy": 50,
                     "laboratory": 40, "nursing_home": 20, "community_health_center": 80,
                     "primary_health_center": 50, "district_hospital": 500,
                     "medical_college": 800, "specialty_hospital": 150}
        for _, row in df.iterrows():
            ft = str(row.get("facilityTypeId", "clinic")).lower()
            base = base_map.get(ft, 40)
            specs = row.get("specialties", [])
            sc = len(specs) if isinstance(specs, list) else 0
            d = row.get("numberDoctors", 1)
            df2 = min(d / 5, 3.0) if pd.notna(d) and d > 0 else 0.5
            load = max(1, int(base * (1 + sc * 0.05) * df2 * np.random.normal(1.0, 0.15)))
            loads.append(load)
            levels.append("high" if load > 300 else ("medium" if load > 100 else "low"))
        df["predicted_daily_patients"] = loads
        df["predicted_load_level"] = levels
        return df

    def _predict_rush(self, df):
        probs = []
        for _, row in df.iterrows():
            p = 0.3
            ft = str(row.get("facilityTypeId", "clinic")).lower()
            if ft in ["hospital", "district_hospital", "medical_college"]:
                p += 0.15
            elif ft in ["clinic", "dentist"]:
                p -= 0.15
            caps = row.get("capability", [])
            if isinstance(caps, list):
                ct = " ".join(caps).lower()
                if "emergency" in ct or "trauma" in ct:
                    p += 0.20
                if "24" in ct or "round the clock" in ct:
                    p += 0.10
            st = str(row.get("state_normalized", "")).lower()
            if st in ["uttar pradesh", "bihar", "madhya pradesh", "west bengal"]:
                p += 0.10
            p = np.clip(p + np.random.normal(0, 0.05), 0.05, 0.95)
            probs.append(round(p, 3))
        df["emergency_rush_prob"] = probs
        df["emergency_rush_level"] = pd.cut(df["emergency_rush_prob"], bins=[0, 0.3, 0.6, 1.0], labels=["low", "moderate", "high"])
        return df

    def _availability_score(self, df):
        df["availability_score"] = (
            (1 - df["predicted_occupancy_rate"]) * 40
            + (df["predicted_beds_free"] / df["predicted_beds_total"].clip(lower=1)) * 30
            + (1 - df["emergency_rush_prob"]) * 30
        ).round(1).clip(0, 100)
        return df
