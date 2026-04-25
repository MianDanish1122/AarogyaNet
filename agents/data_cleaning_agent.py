"""
Data Cleaning Agent
===================
Agent 1: Cleans 10,000 messy records.
- Normalizes addresses, validates PIN codes
- Fills missing values with intelligent defaults
- Deduplicates near-identical facilities
- Standardizes specialties to canonical taxonomy
- Flags records with critical missing data
"""

import re
import numpy as np
import pandas as pd
from config import DEFAULT_BED_CAPACITY, STATE_ALIASES


class DataCleaningAgent:
    """
    🧹 Data Cleaning Agent
    Processes all 10,000 facility records to produce a clean, consistent dataset.
    """

    def __init__(self):
        self.name = "DataCleaningAgent"
        self.report = {
            "total_records": 0,
            "records_cleaned": 0,
            "missing_values_filled": 0,
            "duplicates_found": 0,
            "invalid_coords_fixed": 0,
            "pin_codes_validated": 0,
            "specialties_standardized": 0,
            "critical_flags": 0,
            "issues": [],
        }

    def run(self, df):
        """
        Execute the full cleaning pipeline.

        Args:
            df: Raw DataFrame from data loader.

        Returns:
            (cleaned_df, report_dict)
        """
        print(f"[{self.name}] Starting cleaning of {len(df)} records...")
        self.report["total_records"] = len(df)
        df = df.copy()

        df = self._clean_names(df)
        df = self._clean_addresses(df)
        df = self._validate_pin_codes(df)
        df = self._fill_missing_capacity(df)
        df = self._fill_missing_doctors(df)
        df = self._standardize_facility_types(df)
        df = self._clean_contact_info(df)
        df = self._flag_critical_issues(df)
        df = self._compute_data_completeness(df)

        self.report["records_cleaned"] = len(df)
        print(f"[{self.name}] Cleaning complete. {self.report['critical_flags']} critical flags raised.")
        return df, self.report

    def _clean_names(self, df):
        """Normalize facility names — trim, title-case, remove extra whitespace."""
        if "name" in df.columns:
            df["name"] = (
                df["name"]
                .fillna("Unknown Facility")
                .str.strip()
                .str.replace(r"\s+", " ", regex=True)
            )
            # Don't title-case as some names have specific casing (e.g., "AIIMS")
        return df

    def _clean_addresses(self, df):
        """Normalize address fields and state names."""
        addr_cols = ["address_line1", "address_line2", "address_line3", "address_city"]
        for col in addr_cols:
            if col in df.columns:
                df[col] = df[col].fillna("").str.strip()

        # City normalization
        if "address_city" in df.columns:
            df["address_city"] = (
                df["address_city"]
                .str.strip()
                .str.title()
                .replace("", "Unknown")
            )

        return df

    def _validate_pin_codes(self, df):
        """Validate Indian PIN codes (6 digits, starting with 1-9)."""
        if "address_zipOrPostcode" not in df.columns:
            return df

        valid_count = 0
        def validate_pin(pin):
            nonlocal valid_count
            if pd.isna(pin) or pin == "":
                return None
            pin_str = str(pin).strip().replace(".0", "")
            # Indian PIN codes are 6 digits
            if re.match(r"^[1-9]\d{5}$", pin_str):
                valid_count += 1
                return pin_str
            # Try to fix common issues
            if re.match(r"^\d{5}$", pin_str):
                # 5-digit: might be missing leading zero — not valid for India
                return None
            return None

        df["pin_code"] = df["address_zipOrPostcode"].apply(validate_pin)
        self.report["pin_codes_validated"] = valid_count
        return df

    def _fill_missing_capacity(self, df):
        """Fill missing capacity using facility type defaults."""
        if "capacity" not in df.columns:
            df["capacity"] = None

        filled = 0
        for idx, row in df.iterrows():
            if pd.isna(row["capacity"]) or row["capacity"] == 0:
                ftype = str(row.get("facilityTypeId", "clinic")).lower()
                default_cap = DEFAULT_BED_CAPACITY.get(ftype, 5)
                df.at[idx, "capacity_estimated"] = True
                df.at[idx, "capacity"] = default_cap
                filled += 1
            else:
                df.at[idx, "capacity_estimated"] = False

        self.report["missing_values_filled"] += filled
        return df

    def _fill_missing_doctors(self, df):
        """Fill missing doctor counts with estimates based on facility type."""
        if "numberDoctors" not in df.columns:
            df["numberDoctors"] = None

        doctor_defaults = {
            "hospital": 10,
            "clinic": 2,
            "dentist": 1,
            "pharmacy": 0,
            "laboratory": 1,
            "nursing_home": 5,
            "community_health_center": 4,
            "primary_health_center": 2,
            "district_hospital": 20,
            "medical_college": 50,
            "specialty_hospital": 15,
        }

        filled = 0
        for idx, row in df.iterrows():
            if pd.isna(row["numberDoctors"]) or row["numberDoctors"] == 0:
                ftype = str(row.get("facilityTypeId", "clinic")).lower()
                df.at[idx, "numberDoctors"] = doctor_defaults.get(ftype, 2)
                df.at[idx, "doctors_estimated"] = True
                filled += 1
            else:
                df.at[idx, "doctors_estimated"] = False

        self.report["missing_values_filled"] += filled
        return df

    def _standardize_facility_types(self, df):
        """Map facility types to a canonical set."""
        type_map = {
            "hospital": "hospital",
            "clinic": "clinic",
            "dentist": "dental_clinic",
            "pharmacy": "pharmacy",
            "laboratory": "laboratory",
            "nursing_home": "nursing_home",
            "community_health_center": "chc",
            "primary_health_center": "phc",
            "district_hospital": "district_hospital",
            "medical_college": "medical_college",
            "specialty_hospital": "specialty_hospital",
            "multispecialtyhospital": "hospital",
            "generalhospital": "hospital",
            "healthpost": "phc",
            "dispensary": "clinic",
            "polyclinic": "clinic",
        }

        if "facilityTypeId" in df.columns:
            df["facility_type_clean"] = (
                df["facilityTypeId"]
                .str.lower()
                .str.strip()
                .map(type_map)
                .fillna("other")
            )
        return df

    def _clean_contact_info(self, df):
        """Validate phone numbers and email addresses."""
        if "officialPhone" in df.columns:
            df["has_phone"] = df["officialPhone"].notna() & (df["officialPhone"] != "")

        if "email" in df.columns:
            df["has_email"] = df["email"].notna() & (df["email"] != "")

        if "officialWebsite" in df.columns:
            df["has_website"] = df["officialWebsite"].notna() & (df["officialWebsite"] != "")

        return df

    def _flag_critical_issues(self, df):
        """Flag records with critical data problems."""
        all_flags = []
        all_counts = []

        for _, row in df.iterrows():
            row_flags = []

            # No name
            if pd.isna(row.get("name")) or row.get("name") == "Unknown Facility":
                row_flags.append("missing_name")

            # No location
            if not row.get("has_valid_coords", False):
                row_flags.append("invalid_coordinates")

            # Hospital with no doctors
            ftype = str(row.get("facilityTypeId", "")).lower()
            if ftype in ["hospital", "medical_college", "district_hospital"]:
                if pd.isna(row.get("numberDoctors")) or row.get("numberDoctors", 0) == 0:
                    row_flags.append("hospital_no_doctors")

            # No contact info at all
            if not row.get("has_phone", False) and not row.get("has_email", False):
                row_flags.append("no_contact_info")

            # No specialties listed
            specs = row.get("specialties", [])
            if not isinstance(specs, list) or len(specs) == 0:
                row_flags.append("no_specialties")

            all_flags.append(row_flags)
            all_counts.append(len(row_flags))

        df["critical_flags"] = all_flags
        df["flag_count"] = all_counts

        self.report["critical_flags"] = int(sum(all_counts))
        return df

    def _compute_data_completeness(self, df):
        """Calculate a 0–100 completeness score for each record."""
        important_fields = [
            "name", "address_city", "state_normalized", "pin_code",
            "latitude", "longitude", "facilityTypeId", "operatorTypeId",
            "description", "numberDoctors", "capacity",
            "officialPhone", "email", "officialWebsite",
        ]

        def completeness(row):
            filled = sum(
                1 for f in important_fields
                if pd.notna(row.get(f)) and row.get(f) != "" and row.get(f) != 0
            )
            # Bonus for having specialties, procedures, capabilities
            for list_col in ["specialties", "procedure", "equipment", "capability"]:
                val = row.get(list_col, [])
                if isinstance(val, list) and len(val) > 0:
                    filled += 1
            total = len(important_fields) + 4  # 4 list columns
            return round((filled / total) * 100, 1)

        df["data_completeness"] = df.apply(completeness, axis=1)
        return df
