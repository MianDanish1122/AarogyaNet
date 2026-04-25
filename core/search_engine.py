"""
Search Engine
=============
Multi-attribute semantic search for natural language facility queries.
"""

import re
import pandas as pd


class SearchEngine:
    """🔍 Semantic Search — Parses NL queries into structured facility search."""

    def __init__(self):
        self.name = "SearchEngine"

    def search(self, df, query, top_n=10):
        """
        Search facilities using natural language query.
        Returns list of matching facility dicts with match reasoning.
        """
        query_lower = query.lower().strip()
        parsed = self._parse_query(query_lower)
        candidates = df.copy()

        # Apply filters
        if parsed["state"]:
            mask = candidates["state_normalized"].str.lower().str.contains(parsed["state"], na=False)
            if mask.any():
                candidates = candidates[mask]

        if parsed["city"]:
            mask = candidates["address_city"].str.lower().str.contains(parsed["city"], na=False)
            if mask.any():
                candidates = candidates[mask]

        if parsed["specialty"]:
            mask = candidates["specialties"].apply(
                lambda x: any(parsed["specialty"] in s.lower() for s in x) if isinstance(x, list) else False
            )
            if mask.any():
                candidates = candidates[mask]

        if parsed["procedure"]:
            mask = candidates["search_text"].str.contains(parsed["procedure"], na=False)
            if mask.any():
                candidates = candidates[mask]

        if parsed["facility_type"]:
            mask = candidates["facilityTypeId"].str.lower().str.contains(parsed["facility_type"], na=False)
            if mask.any():
                candidates = candidates[mask]

        # Text relevance scoring
        candidates["relevance"] = candidates["search_text"].apply(
            lambda t: self._relevance_score(t, query_lower)
        )

        # Combined score
        trust_col = "trust_score" if "trust_score" in candidates.columns else "data_completeness"
        candidates["search_score"] = (
            candidates["relevance"] * 0.5
            + candidates[trust_col].fillna(50) * 0.3
            + candidates.get("availability_score", pd.Series(50, index=candidates.index)).fillna(50) * 0.2
        ).round(1)

        top = candidates.nlargest(top_n, "search_score")

        results = []
        for _, row in top.iterrows():
            results.append({
                "facility_id": int(row.get("facility_id", 0)),
                "name": row.get("name", ""),
                "city": row.get("address_city", ""),
                "state": row.get("state_normalized", ""),
                "facility_type": row.get("facilityTypeId", ""),
                "specialties": row.get("specialties", [])[:5],
                "trust_score": round(row.get(trust_col, 50), 1),
                "search_score": round(row.get("search_score", 0), 1),
                "description": str(row.get("description", ""))[:200],
                "latitude": row.get("latitude"),
                "longitude": row.get("longitude"),
                "phone": row.get("officialPhone", ""),
                "beds_free": int(row.get("predicted_beds_free", 0)) if pd.notna(row.get("predicted_beds_free")) else 0,
                "match_reason": self._match_reason(row, parsed),
            })

        return {"query": query, "parsed": parsed, "total_matches": len(candidates), "results": results}

    def _parse_query(self, query):
        """Extract structured filters from natural language."""
        parsed = {"state": None, "city": None, "specialty": None, "procedure": None, "facility_type": None, "emergency": False}

        # Indian states
        states = ["uttar pradesh", "bihar", "maharashtra", "karnataka", "tamil nadu",
                  "madhya pradesh", "rajasthan", "gujarat", "west bengal", "andhra pradesh",
                  "telangana", "kerala", "delhi", "haryana", "punjab", "odisha",
                  "jharkhand", "chhattisgarh", "assam", "goa", "himachal pradesh",
                  "uttarakhand", "jammu", "kashmir", "manipur", "meghalaya",
                  "mizoram", "nagaland", "sikkim", "tripura", "arunachal pradesh"]
        for s in states:
            if s in query:
                parsed["state"] = s
                break

        # Major cities
        cities = ["mumbai", "delhi", "bangalore", "hyderabad", "chennai", "kolkata",
                  "pune", "ahmedabad", "jaipur", "lucknow", "kanpur", "nagpur",
                  "patna", "indore", "bhopal", "noida", "gurgaon", "chandigarh",
                  "varanasi", "agra", "surat", "rajkot", "ludhiana", "ranchi"]
        for c in cities:
            if c in query:
                parsed["city"] = c
                break

        # Specialties
        specialties = ["cardiology", "oncology", "dialysis", "surgery", "orthopedic",
                       "ophthalmology", "dentistry", "pediatric", "neonatal", "neurology",
                       "dermatology", "gastroenterology", "ent", "urology", "psychiatry",
                       "gynecology", "obstetrics", "radiology", "pathology", "emergency",
                       "trauma", "icu", "physiotherapy", "ayurveda", "homeopathy"]
        for s in specialties:
            if s in query:
                parsed["specialty"] = s
                break

        # Procedures
        procedures = ["appendectomy", "caesarean", "bypass", "angioplasty", "dialysis",
                      "chemotherapy", "mri", "ct scan", "xray", "ultrasound", "endoscopy",
                      "laparoscopy", "transplant", "cataract", "lasik"]
        for p in procedures:
            if p in query:
                parsed["procedure"] = p
                break

        # Facility types
        if "hospital" in query:
            parsed["facility_type"] = "hospital"
        elif "clinic" in query:
            parsed["facility_type"] = "clinic"
        elif "phc" in query or "primary health" in query:
            parsed["facility_type"] = "primary_health_center"

        # Emergency
        if "emergency" in query or "urgent" in query:
            parsed["emergency"] = True

        return parsed

    def _relevance_score(self, text, query):
        """Simple TF-based relevance."""
        if not isinstance(text, str):
            return 0
        words = query.split()
        matches = sum(1 for w in words if w in text)
        return round(matches / max(len(words), 1) * 100, 1)

    def _match_reason(self, row, parsed):
        parts = []
        if parsed["specialty"]:
            specs = row.get("specialties", [])
            if isinstance(specs, list) and any(parsed["specialty"] in s.lower() for s in specs):
                parts.append(f"✅ Has {parsed['specialty']}")
        if parsed["state"] and parsed["state"] in str(row.get("state_normalized", "")).lower():
            parts.append(f"📍 Located in {parsed['state'].title()}")
        if parsed["city"] and parsed["city"] in str(row.get("address_city", "")).lower():
            parts.append(f"🏙️ In {parsed['city'].title()}")
        trust = row.get("trust_score", row.get("data_completeness", 50))
        parts.append(f"🛡️ Trust: {round(trust)}/100")
        return " | ".join(parts) if parts else "General match"
