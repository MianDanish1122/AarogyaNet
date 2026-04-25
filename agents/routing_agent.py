"""
Routing Agent
=============
Agent 3: Suggests BEST hospital based on distance, availability, and emergency priority.
"""

import math
import pandas as pd
from config import ROUTE_WEIGHT_DISTANCE, ROUTE_WEIGHT_CAPABILITY, ROUTE_WEIGHT_TRUST, ROUTE_WEIGHT_AVAILABILITY


def _haversine(lat1, lon1, lat2, lon2):
    """Calculate distance in km between two lat/lng points."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class RoutingAgent:
    """🗺️ Routing Agent — Multi-criteria hospital recommender."""

    def __init__(self):
        self.name = "RoutingAgent"

    def find_best(self, df, patient_lat, patient_lng, required_specialty=None,
                  required_procedure=None, max_distance_km=100, top_n=5, emergency=False):
        """
        Find the best hospitals for a patient.

        Args:
            df: Cleaned DataFrame with trust_score & availability_score.
            patient_lat, patient_lng: Patient's location.
            required_specialty: e.g. "cardiology"
            required_procedure: e.g. "dialysis"
            max_distance_km: Maximum search radius.
            top_n: Number of results to return.
            emergency: If True, prioritize emergency-capable facilities.

        Returns:
            List of dicts with facility details, scores, and reasoning.
        """
        print(f"[{self.name}] Routing from ({patient_lat}, {patient_lng})...")
        candidates = df[df["has_valid_coords"] == True].copy()

        # Calculate distances
        candidates["distance_km"] = candidates.apply(
            lambda r: _haversine(patient_lat, patient_lng, r["latitude"], r["longitude"]), axis=1
        )
        candidates = candidates[candidates["distance_km"] <= max_distance_km]

        if len(candidates) == 0:
            # Expand search radius
            candidates = df[df["has_valid_coords"] == True].copy()
            candidates["distance_km"] = candidates.apply(
                lambda r: _haversine(patient_lat, patient_lng, r["latitude"], r["longitude"]), axis=1
            )
            candidates = candidates.nsmallest(top_n * 2, "distance_km")

        # Filter by specialty
        if required_specialty:
            spec_lower = required_specialty.lower()
            mask = candidates["specialties"].apply(
                lambda x: any(spec_lower in s.lower() for s in x) if isinstance(x, list) else False
            )
            spec_candidates = candidates[mask]
            if len(spec_candidates) > 0:
                candidates = spec_candidates

        # Filter by procedure
        if required_procedure:
            proc_lower = required_procedure.lower()
            mask = candidates["procedure"].apply(
                lambda x: any(proc_lower in p.lower() for p in x) if isinstance(x, list) else False
            ) | candidates["capability"].apply(
                lambda x: any(proc_lower in c.lower() for c in x) if isinstance(x, list) else False
            )
            proc_candidates = candidates[mask]
            if len(proc_candidates) > 0:
                candidates = proc_candidates

        # Emergency filter
        if emergency:
            emerg_mask = candidates["capability"].apply(
                lambda x: any("emergency" in c.lower() or "trauma" in c.lower() for c in x) if isinstance(x, list) else False
            )
            emerg_candidates = candidates[emerg_mask]
            if len(emerg_candidates) > 0:
                candidates = emerg_candidates

        # Compute routing score
        max_dist = candidates["distance_km"].max() if len(candidates) > 0 else 1
        max_dist = max(max_dist, 1)

        candidates["distance_score"] = (1 - candidates["distance_km"] / max_dist) * 100
        candidates["capability_score"] = candidates.apply(self._capability_score, axis=1)
        trust_col = "trust_score" if "trust_score" in candidates.columns else "data_completeness"
        avail_col = "availability_score" if "availability_score" in candidates.columns else "data_completeness"

        candidates["route_score"] = (
            ROUTE_WEIGHT_DISTANCE * candidates["distance_score"]
            + ROUTE_WEIGHT_CAPABILITY * candidates["capability_score"]
            + ROUTE_WEIGHT_TRUST * candidates[trust_col].fillna(50)
            + ROUTE_WEIGHT_AVAILABILITY * candidates[avail_col].fillna(50)
        ).round(1)

        top = candidates.nlargest(top_n, "route_score")

        results = []
        for _, row in top.iterrows():
            reasoning = self._build_reasoning(row, required_specialty, required_procedure, emergency)
            results.append({
                "facility_id": int(row.get("facility_id", 0)),
                "name": row.get("name", "Unknown"),
                "city": row.get("address_city", ""),
                "state": row.get("state_normalized", ""),
                "distance_km": round(row["distance_km"], 1),
                "route_score": round(row["route_score"], 1),
                "trust_score": round(row.get(trust_col, 50), 1),
                "availability_score": round(row.get(avail_col, 50), 1),
                "beds_free": int(row.get("predicted_beds_free", 0)),
                "specialties": row.get("specialties", [])[:5],
                "phone": row.get("officialPhone", ""),
                "latitude": row.get("latitude"),
                "longitude": row.get("longitude"),
                "reasoning": reasoning,
                "facility_type": row.get("facilityTypeId", ""),
            })

        print(f"[{self.name}] Found {len(results)} matches.")
        return results

    def _capability_score(self, row):
        score = 30
        specs = row.get("specialties", [])
        if isinstance(specs, list):
            score += min(len(specs) * 5, 30)
        procs = row.get("procedure", [])
        if isinstance(procs, list):
            score += min(len(procs) * 3, 20)
        equip = row.get("equipment", [])
        if isinstance(equip, list):
            score += min(len(equip) * 5, 20)
        return min(score, 100)

    def _build_reasoning(self, row, specialty, procedure, emergency):
        parts = []
        parts.append(f"📍 {round(row['distance_km'], 1)} km away")
        if row.get("predicted_beds_free", 0) > 0:
            parts.append(f"🛏️ {int(row['predicted_beds_free'])} beds available")
        else:
            parts.append("⚠️ Beds may be limited")
        specs = row.get("specialties", [])
        if isinstance(specs, list) and specialty:
            matched = [s for s in specs if specialty.lower() in s.lower()]
            if matched:
                parts.append(f"✅ Has {specialty} specialty")
        trust = row.get("trust_score", row.get("data_completeness", 50))
        if trust > 70:
            parts.append(f"🛡️ Trust score: {round(trust)}/100")
        elif trust > 40:
            parts.append(f"⚠️ Moderate trust: {round(trust)}/100")
        else:
            parts.append(f"🚨 Low trust: {round(trust)}/100")
        return " | ".join(parts)
