"""
Alert Agent
===========
Agent 4: Sends alerts — "Hospital full", "Doctor unavailable", etc.
"""

import pandas as pd
from config import (
    ALERT_CAPACITY_WARNING, ALERT_CAPACITY_CRITICAL,
    ALERT_MIN_DOCTORS_HOSPITAL, ALERT_MIN_DOCTORS_CLINIC,
)


class AlertAgent:
    """🚨 Alert Agent — Monitors facilities and generates alerts."""

    def __init__(self):
        self.name = "AlertAgent"

    def run(self, df):
        """Generate alerts for all facilities. Returns list of alert dicts."""
        print(f"[{self.name}] Scanning {len(df)} facilities for alerts...")
        alerts = []

        for _, row in df.iterrows():
            fid = int(row.get("facility_id", 0))
            name = row.get("name", "Unknown")
            city = row.get("address_city", "")
            state = row.get("state_normalized", "")

            # 1. Hospital Full
            occ = row.get("predicted_occupancy_rate", 0)
            if occ >= ALERT_CAPACITY_CRITICAL:
                alerts.append({
                    "facility_id": fid, "name": name, "city": city, "state": state,
                    "severity": "critical", "type": "capacity",
                    "message": f"🚨 CRITICAL: {name} is at {round(occ*100)}% capacity — virtually full",
                    "action": "Divert patients to nearby facilities",
                })
            elif occ >= ALERT_CAPACITY_WARNING:
                alerts.append({
                    "facility_id": fid, "name": name, "city": city, "state": state,
                    "severity": "warning", "type": "capacity",
                    "message": f"⚠️ WARNING: {name} is at {round(occ*100)}% capacity",
                    "action": "Monitor closely and prepare overflow plan",
                })

            # 2. Doctor Unavailable
            ft = str(row.get("facilityTypeId", "")).lower()
            docs = row.get("numberDoctors", 0)
            if ft in ["hospital", "district_hospital", "medical_college"]:
                if pd.notna(docs) and docs < ALERT_MIN_DOCTORS_HOSPITAL:
                    alerts.append({
                        "facility_id": fid, "name": name, "city": city, "state": state,
                        "severity": "warning", "type": "staffing",
                        "message": f"⚠️ {name} has only {int(docs)} doctor(s) — below minimum of {ALERT_MIN_DOCTORS_HOSPITAL}",
                        "action": "Request additional medical staff deployment",
                    })
            elif ft in ["clinic", "dentist", "primary_health_center"]:
                if pd.isna(docs) or docs < ALERT_MIN_DOCTORS_CLINIC:
                    alerts.append({
                        "facility_id": fid, "name": name, "city": city, "state": state,
                        "severity": "warning", "type": "staffing",
                        "message": f"⚠️ {name} may have no doctor available",
                        "action": "Verify staff availability before referral",
                    })

            # 3. Equipment Gap — claims specialty but lacks equipment
            specs = row.get("specialties", [])
            equip = row.get("equipment", [])
            if isinstance(specs, list) and isinstance(equip, list):
                spec_text = " ".join(specs).lower()
                if ("surgery" in spec_text or "icu" in spec_text) and len(equip) == 0:
                    alerts.append({
                        "facility_id": fid, "name": name, "city": city, "state": state,
                        "severity": "warning", "type": "equipment",
                        "message": f"⚠️ {name} claims surgery/ICU capability but lists no equipment",
                        "action": "Verify equipment availability on-site",
                    })

            # 4. Trust Violation
            trust = row.get("trust_score", row.get("data_completeness", 50))
            if pd.notna(trust) and trust < 30:
                alerts.append({
                    "facility_id": fid, "name": name, "city": city, "state": state,
                    "severity": "critical", "type": "trust",
                    "message": f"🚨 {name} has critically low trust score ({round(trust)}/100)",
                    "action": "Do not recommend until manually verified",
                })

            # 5. No Contact Info
            has_phone = row.get("has_phone", False)
            has_email = row.get("has_email", False)
            if not has_phone and not has_email:
                if ft in ["hospital", "district_hospital"]:
                    alerts.append({
                        "facility_id": fid, "name": name, "city": city, "state": state,
                        "severity": "info", "type": "contact",
                        "message": f"ℹ️ {name} has no contact information on file",
                        "action": "Update contact details from official sources",
                    })

        # Sort by severity
        sev_order = {"critical": 0, "warning": 1, "info": 2}
        alerts.sort(key=lambda a: sev_order.get(a["severity"], 3))

        print(f"[{self.name}] Generated {len(alerts)} alerts ({sum(1 for a in alerts if a['severity']=='critical')} critical).")
        return alerts
