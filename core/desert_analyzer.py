"""
Desert Analyzer
===============
Identifies medical deserts — regions with zero or insufficient
coverage for critical specialties like Oncology, Dialysis, Trauma.
"""

import pandas as pd
import numpy as np
from config import CRITICAL_SPECIALTIES


class DesertAnalyzer:
    """🏜️ Medical Desert Analyzer — Geographic gap detection."""

    def __init__(self):
        self.name = "DesertAnalyzer"

    def run(self, df):
        """
        Analyze medical deserts by state and PIN code.
        Returns: (state_analysis, pin_analysis, summary)
        """
        print(f"[{self.name}] Analyzing medical deserts across {len(df)} facilities...")

        state_analysis = self._analyze_by_state(df)
        pin_analysis = self._analyze_by_pin(df)
        summary = self._build_summary(state_analysis, pin_analysis, df)

        print(f"[{self.name}] Found {summary['total_desert_zones']} desert zones.")
        return state_analysis, pin_analysis, summary

    def _analyze_by_state(self, df):
        """Per-state analysis of specialty coverage."""
        states = df["state_normalized"].dropna().unique()
        results = []

        for state in states:
            state_df = df[df["state_normalized"] == state]
            total = len(state_df)

            # Count facilities per critical specialty
            coverage = {}
            for spec in CRITICAL_SPECIALTIES:
                count = state_df["specialties"].apply(
                    lambda x: any(spec in s.lower() for s in x) if isinstance(x, list) else False
                ).sum()
                coverage[spec] = int(count)

            missing = [s for s, c in coverage.items() if c == 0]
            low = [s for s, c in coverage.items() if 0 < c <= 2]

            # Compute desert severity (0-100, higher = worse)
            missing_pct = len(missing) / len(CRITICAL_SPECIALTIES)
            avg_trust = state_df["trust_score"].mean() if "trust_score" in state_df.columns else 50
            severity = round(missing_pct * 60 + (1 - avg_trust / 100) * 40, 1)

            # Get center coordinates for the state
            lat = state_df["latitude"].mean() if state_df["latitude"].notna().any() else None
            lng = state_df["longitude"].mean() if state_df["longitude"].notna().any() else None

            results.append({
                "state": state,
                "total_facilities": total,
                "coverage": coverage,
                "missing_specialties": missing,
                "low_coverage_specialties": low,
                "desert_severity": severity,
                "latitude": lat,
                "longitude": lng,
            })

        results.sort(key=lambda x: x["desert_severity"], reverse=True)
        return results

    def _analyze_by_pin(self, df):
        """Per-PIN code analysis for granular desert mapping."""
        pin_df = df[df["pin_code"].notna()].copy()
        if len(pin_df) == 0:
            return []

        pins = pin_df["pin_code"].unique()
        results = []

        for pin in pins:
            pf = pin_df[pin_df["pin_code"] == pin]
            total = len(pf)

            has_emergency = pf["capability"].apply(
                lambda x: any("emergency" in c.lower() for c in x) if isinstance(x, list) else False
            ).any()

            has_surgery = pf["specialties"].apply(
                lambda x: any("surgery" in s.lower() for s in x) if isinstance(x, list) else False
            ).any()

            spec_count = set()
            for specs in pf["specialties"]:
                if isinstance(specs, list):
                    for s in specs:
                        spec_count.add(s.lower())

            severity = 0
            if not has_emergency:
                severity += 30
            if not has_surgery:
                severity += 20
            if len(spec_count) < 3:
                severity += 25
            if total < 3:
                severity += 25

            lat = pf["latitude"].mean()
            lng = pf["longitude"].mean()
            state = pf["state_normalized"].mode().iloc[0] if len(pf["state_normalized"].mode()) > 0 else ""
            city = pf["address_city"].mode().iloc[0] if len(pf["address_city"].mode()) > 0 else ""

            results.append({
                "pin_code": pin,
                "state": state,
                "city": city,
                "total_facilities": total,
                "unique_specialties": len(spec_count),
                "has_emergency": bool(has_emergency),
                "has_surgery": bool(has_surgery),
                "desert_severity": severity,
                "latitude": float(lat) if pd.notna(lat) else None,
                "longitude": float(lng) if pd.notna(lng) else None,
            })

        results.sort(key=lambda x: x["desert_severity"], reverse=True)
        return results

    def _build_summary(self, state_analysis, pin_analysis, df):
        high_risk_states = [s for s in state_analysis if s["desert_severity"] > 60]
        desert_pins = [p for p in pin_analysis if p["desert_severity"] > 50]

        return {
            "total_states_analyzed": len(state_analysis),
            "total_pins_analyzed": len(pin_analysis),
            "high_risk_states": len(high_risk_states),
            "desert_pin_zones": len(desert_pins),
            "total_desert_zones": len(high_risk_states) + len(desert_pins),
            "worst_states": [s["state"] for s in high_risk_states[:5]],
            "critical_specialties_tracked": CRITICAL_SPECIALTIES,
            "national_avg_trust": round(df["trust_score"].mean(), 1) if "trust_score" in df.columns else 0,
        }
