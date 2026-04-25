"""
Data Loader
===========
Loads the 10K India facility CSV, parses JSON columns,
normalizes types, and builds an in-memory facility index.
"""

import ast
import json
import pandas as pd
import numpy as np
from config import DATA_FILE, STATE_ALIASES, INDIA_LAT_MIN, INDIA_LAT_MAX, INDIA_LNG_MIN, INDIA_LNG_MAX


def _safe_parse_list(val):
    """Parse a string that looks like a JSON list into an actual list."""
    if pd.isna(val) or val == "" or val == "[]":
        return []
    if isinstance(val, list):
        return val
    try:
        parsed = json.loads(val.replace("'", '"'))
        if isinstance(parsed, list):
            return parsed
        return [parsed]
    except (json.JSONDecodeError, AttributeError):
        try:
            parsed = ast.literal_eval(val)
            if isinstance(parsed, list):
                return parsed
            return [parsed]
        except (ValueError, SyntaxError):
            return [str(val)]


def _normalize_state(state):
    """Normalize Indian state names using alias mapping."""
    if pd.isna(state) or state == "":
        return "Unknown"
    key = str(state).strip().lower()
    return STATE_ALIASES.get(key, str(state).strip().title())


def load_dataset():
    """
    Load and preprocess the 10K facility dataset.

    Returns:
        pd.DataFrame with cleaned columns and parsed arrays.
    """
    print("[DataLoader] Loading dataset from CSV...")
    df = pd.read_csv(DATA_FILE, low_memory=False)
    print(f"[DataLoader] Loaded {len(df)} rows, {len(df.columns)} columns")

    # ── Assign unique IDs ─────────────────────────────────────────────────
    df["facility_id"] = range(1, len(df) + 1)

    # ── Parse list columns ────────────────────────────────────────────────
    list_columns = ["phone_numbers", "websites", "specialties", "procedure", "equipment", "capability"]
    for col in list_columns:
        if col in df.columns:
            df[col] = df[col].apply(_safe_parse_list)

    # ── Normalize state names ─────────────────────────────────────────────
    if "address_stateOrRegion" in df.columns:
        df["state_normalized"] = df["address_stateOrRegion"].apply(_normalize_state)

    # ── Numeric columns ──────────────────────────────────────────────────
    numeric_cols = [
        "numberDoctors", "capacity", "distinct_social_media_presence_count",
        "number_of_facts_about_the_organization", "post_metrics_post_count",
        "engagement_metrics_n_followers", "engagement_metrics_n_likes",
        "engagement_metrics_n_engagements", "latitude", "longitude",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # ── Boolean columns ──────────────────────────────────────────────────
    bool_cols = ["affiliated_staff_presence", "custom_logo_presence"]
    for col in bool_cols:
        if col in df.columns:
            df[col] = df[col].apply(
                lambda x: True if str(x).upper() == "TRUE" else (
                    False if str(x).upper() == "FALSE" else None
                )
            )

    # ── Validate coordinates ─────────────────────────────────────────────
    df["has_valid_coords"] = (
        df["latitude"].notna()
        & df["longitude"].notna()
        & (df["latitude"] >= INDIA_LAT_MIN)
        & (df["latitude"] <= INDIA_LAT_MAX)
        & (df["longitude"] >= INDIA_LNG_MIN)
        & (df["longitude"] <= INDIA_LNG_MAX)
    )

    # ── Build combined text for search ───────────────────────────────────
    df["search_text"] = (
        df["name"].fillna("")
        + " " + df["description"].fillna("")
        + " " + df["specialties"].apply(lambda x: " ".join(x) if isinstance(x, list) else "")
        + " " + df["procedure"].apply(lambda x: " ".join(x) if isinstance(x, list) else "")
        + " " + df["capability"].apply(lambda x: " ".join(x) if isinstance(x, list) else "")
        + " " + df["address_city"].fillna("")
        + " " + df["state_normalized"].fillna("")
    ).str.lower()

    # ── Facility type normalization ──────────────────────────────────────
    if "facilityTypeId" in df.columns:
        df["facilityTypeId"] = df["facilityTypeId"].fillna("unknown").str.lower().str.strip()

    if "operatorTypeId" in df.columns:
        df["operatorTypeId"] = df["operatorTypeId"].fillna("unknown").str.lower().str.strip()

    print(f"[DataLoader] Preprocessing complete. {df['has_valid_coords'].sum()} facilities with valid coordinates.")
    return df
