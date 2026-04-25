"""
Trust Scorer
============
Contradiction detection engine — cross-references claims vs evidence
and assigns 0-100 trust scores with row-level citations.
"""

import pandas as pd
import numpy as np
from config import (
    TRUST_WEIGHT_EVIDENCE, TRUST_WEIGHT_CONSISTENCY,
    TRUST_WEIGHT_DIGITAL, TRUST_WEIGHT_FRESHNESS,
    SPECIALTY_REQUIREMENTS,
)


class TrustScorer:
    """🛡️ Trust Scorer — Finds contradictions and scores reliability."""

    def __init__(self):
        self.name = "TrustScorer"

    def run(self, df):
        """Score every facility. Returns df with trust_score + citations."""
        print(f"[{self.name}] Scoring {len(df)} facilities...")
        df = df.copy()

        df["evidence_score"] = df.apply(self._evidence_score, axis=1)
        df["consistency_score"] = df.apply(self._consistency_score, axis=1)
        df["digital_score"] = df.apply(self._digital_score, axis=1)
        df["freshness_score"] = df.apply(self._freshness_score, axis=1)
        df["contradictions"] = df.apply(self._find_contradictions, axis=1)
        df["contradiction_count"] = df["contradictions"].apply(len)

        df["trust_score"] = (
            TRUST_WEIGHT_EVIDENCE * df["evidence_score"]
            + TRUST_WEIGHT_CONSISTENCY * df["consistency_score"]
            + TRUST_WEIGHT_DIGITAL * df["digital_score"]
            + TRUST_WEIGHT_FRESHNESS * df["freshness_score"]
        ).round(1).clip(0, 100)

        # Penalize for contradictions
        df["trust_score"] = (df["trust_score"] - df["contradiction_count"] * 8).clip(0, 100)

        df["trust_level"] = pd.cut(
            df["trust_score"], bins=[0, 30, 50, 70, 85, 100],
            labels=["critical", "low", "medium", "high", "verified"]
        )

        avg = round(df["trust_score"].mean(), 1)
        print(f"[{self.name}] Done. Avg trust: {avg}/100. {(df['contradiction_count'] > 0).sum()} facilities with contradictions.")
        return df

    def _evidence_score(self, row):
        """How many expected fields are actually filled?"""
        checks = [
            pd.notna(row.get("name")) and row.get("name") != "Unknown Facility",
            pd.notna(row.get("address_city")) and row.get("address_city") != "",
            row.get("has_valid_coords", False),
            pd.notna(row.get("pin_code")),
            pd.notna(row.get("description")) and len(str(row.get("description", ""))) > 20,
            pd.notna(row.get("numberDoctors")) and not row.get("doctors_estimated", True),
            pd.notna(row.get("capacity")) and not row.get("capacity_estimated", True),
            isinstance(row.get("specialties"), list) and len(row.get("specialties", [])) > 0,
            isinstance(row.get("procedure"), list) and len(row.get("procedure", [])) > 0,
            isinstance(row.get("capability"), list) and len(row.get("capability", [])) > 0,
            isinstance(row.get("equipment"), list) and len(row.get("equipment", [])) > 0,
            row.get("has_phone", False),
            row.get("has_email", False),
        ]
        return round(sum(checks) / len(checks) * 100, 1)

    def _consistency_score(self, row):
        """Do claims match the evidence?"""
        score = 70  # Base
        specs = row.get("specialties", [])
        if not isinstance(specs, list):
            specs = []
        equip = row.get("equipment", [])
        if not isinstance(equip, list):
            equip = []
        caps = row.get("capability", [])
        if not isinstance(caps, list):
            caps = []
        docs = row.get("numberDoctors", 0)
        if pd.isna(docs):
            docs = 0

        spec_text = " ".join(specs).lower()
        cap_text = " ".join(caps).lower()

        # Surgery claimed but few doctors
        if ("surgery" in spec_text or "surgical" in cap_text) and docs < 3:
            score -= 15
        # ICU claimed but no equipment
        if "icu" in spec_text and len(equip) == 0:
            score -= 15
        # Emergency claimed but only 1 doctor
        if ("emergency" in spec_text or "emergency" in cap_text) and docs < 2:
            score -= 10
        # Many specialties but few doctors
        if len(specs) > 5 and docs < 3:
            score -= 10
        # Has procedures listed → bonus
        procs = row.get("procedure", [])
        if isinstance(procs, list) and len(procs) > 3:
            score += 10
        # Has capabilities listed → bonus
        if len(caps) > 3:
            score += 10

        return max(0, min(100, score))

    def _digital_score(self, row):
        """Website and social media presence."""
        score = 0
        if row.get("has_website", False):
            score += 30
        sm = row.get("distinct_social_media_presence_count", 0)
        if pd.notna(sm):
            score += min(int(sm) * 10, 30)
        if row.get("custom_logo_presence"):
            score += 15
        if row.get("affiliated_staff_presence"):
            score += 15
        followers = row.get("engagement_metrics_n_followers", 0)
        if pd.notna(followers) and followers > 100:
            score += 10
        return min(score, 100)

    def _freshness_score(self, row):
        """How recently was data updated?"""
        score = 50  # Default middle
        recency = row.get("recency_of_page_update")
        if pd.notna(recency):
            score = 80
        post_date = row.get("post_metrics_most_recent_social_media_post_date")
        if pd.notna(post_date):
            score = max(score, 70)
        post_count = row.get("post_metrics_post_count", 0)
        if pd.notna(post_count) and post_count > 5:
            score = max(score, 75)
        return score

    def _find_contradictions(self, row):
        """Return list of contradiction strings (citations)."""
        contras = []
        specs = row.get("specialties", [])
        if not isinstance(specs, list):
            specs = []
        equip = row.get("equipment", [])
        if not isinstance(equip, list):
            equip = []
        caps = row.get("capability", [])
        if not isinstance(caps, list):
            caps = []
        docs = row.get("numberDoctors", 0)
        if pd.isna(docs):
            docs = 0
        cap = row.get("capacity", 0)
        if pd.isna(cap):
            cap = 0

        spec_text = " ".join(specs).lower()
        cap_text = " ".join(caps).lower()

        if ("surgery" in spec_text or "surgical" in cap_text) and docs < 2:
            contras.append("Claims surgery capability but has <2 doctors (no anesthesiologist likely)")
        if "icu" in spec_text and len(equip) == 0:
            contras.append("Claims ICU but lists no equipment")
        if ("emergency" in cap_text or "24" in cap_text) and docs < 2:
            contras.append("Claims 24/7 emergency but has <2 doctors for rotation")
        if len(specs) > 8 and docs < 3:
            contras.append(f"Lists {len(specs)} specialties but only {int(docs)} doctor(s)")
        if ("hospital" in str(row.get("facilityTypeId", "")).lower()) and cap < 5 and not row.get("capacity_estimated", True):
            contras.append(f"Classified as hospital but capacity is only {int(cap)}")

        return contras
