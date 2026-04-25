"""
API Routes
==========
REST API endpoints for the AarogyaNet dashboard.
"""

from flask import Blueprint, request, jsonify

api = Blueprint("api", __name__)

# These will be set by app.py after initialization
_state = {}


def init_api(df, agents, core, alerts_data, desert_data):
    """Initialize API with pre-computed data."""
    _state["df"] = df
    _state["agents"] = agents
    _state["core"] = core
    _state["alerts"] = alerts_data
    _state["desert_state"] = desert_data[0]
    _state["desert_pin"] = desert_data[1]
    _state["desert_summary"] = desert_data[2]


@api.route("/api/stats")
def get_stats():
    """Dashboard aggregate statistics."""
    df = _state["df"]
    trust_col = "trust_score" if "trust_score" in df.columns else "data_completeness"
    return jsonify({
        "total_facilities": len(df),
        "total_states": int(df["state_normalized"].nunique()),
        "total_cities": int(df["address_city"].nunique()),
        "avg_trust_score": round(df[trust_col].mean(), 1),
        "facilities_with_coords": int(df["has_valid_coords"].sum()),
        "critical_alerts": sum(1 for a in _state["alerts"] if a["severity"] == "critical"),
        "warning_alerts": sum(1 for a in _state["alerts"] if a["severity"] == "warning"),
        "high_trust": int((df[trust_col] >= 70).sum()),
        "low_trust": int((df[trust_col] < 30).sum()),
        "desert_zones": _state["desert_summary"]["total_desert_zones"],
        "facility_types": df["facilityTypeId"].value_counts().head(10).to_dict(),
        "state_distribution": df["state_normalized"].value_counts().head(15).to_dict(),
        "trust_distribution": {
            "0-20": int((df[trust_col] < 20).sum()),
            "20-40": int(((df[trust_col] >= 20) & (df[trust_col] < 40)).sum()),
            "40-60": int(((df[trust_col] >= 40) & (df[trust_col] < 60)).sum()),
            "60-80": int(((df[trust_col] >= 60) & (df[trust_col] < 80)).sum()),
            "80-100": int((df[trust_col] >= 80).sum()),
        },
    })


@api.route("/api/facilities")
def get_facilities():
    """List facilities with optional filters. Returns paginated results."""
    df = _state["df"]
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    state = request.args.get("state")
    city = request.args.get("city")
    ftype = request.args.get("type")
    min_trust = request.args.get("min_trust", type=float)

    filtered = df.copy()
    if state:
        filtered = filtered[filtered["state_normalized"].str.lower() == state.lower()]
    if city:
        filtered = filtered[filtered["address_city"].str.lower().str.contains(city.lower(), na=False)]
    if ftype:
        filtered = filtered[filtered["facilityTypeId"].str.lower() == ftype.lower()]
    trust_col = "trust_score" if "trust_score" in df.columns else "data_completeness"
    if min_trust:
        filtered = filtered[filtered[trust_col] >= min_trust]

    total = len(filtered)
    start = (page - 1) * per_page
    end = start + per_page
    page_df = filtered.iloc[start:end]

    facilities = []
    for _, row in page_df.iterrows():
        facilities.append(_facility_to_dict(row))

    return jsonify({"total": total, "page": page, "per_page": per_page, "facilities": facilities})


@api.route("/api/facility/<int:fid>")
def get_facility(fid):
    """Single facility detail."""
    df = _state["df"]
    row = df[df["facility_id"] == fid]
    if len(row) == 0:
        return jsonify({"error": "Facility not found"}), 404
    return jsonify(_facility_to_dict(row.iloc[0], full=True))


@api.route("/api/search", methods=["POST"])
def search():
    """Natural language facility search."""
    data = request.get_json() or {}
    query = data.get("query", "")
    if not query:
        return jsonify({"error": "Query required"}), 400
    engine = _state["core"]["search"]
    results = engine.search(_state["df"], query, top_n=int(data.get("top_n", 10)))
    return jsonify(results)


@api.route("/api/agents/route", methods=["POST"])
def route_patient():
    """Find best hospital for a patient."""
    data = request.get_json() or {}
    lat = data.get("latitude")
    lng = data.get("longitude")
    if lat is None or lng is None:
        return jsonify({"error": "latitude and longitude required"}), 400
    router = _state["agents"]["routing"]
    results = router.find_best(
        _state["df"],
        float(lat), float(lng),
        required_specialty=data.get("specialty"),
        required_procedure=data.get("procedure"),
        max_distance_km=float(data.get("max_distance", 100)),
        top_n=int(data.get("top_n", 5)),
        emergency=data.get("emergency", False),
    )
    return jsonify({"patient_location": {"lat": lat, "lng": lng}, "results": results})


@api.route("/api/agents/alerts")
def get_alerts():
    """Current alert feed."""
    severity = request.args.get("severity")
    alerts = _state["alerts"]
    if severity:
        alerts = [a for a in alerts if a["severity"] == severity]
    limit = int(request.args.get("limit", 100))
    return jsonify({"total": len(alerts), "alerts": alerts[:limit]})


@api.route("/api/trust-scores")
def get_trust_scores():
    """All trust scores for map overlay."""
    df = _state["df"]
    trust_col = "trust_score" if "trust_score" in df.columns else "data_completeness"
    valid = df[df["has_valid_coords"] == True][["facility_id", "name", "latitude", "longitude", trust_col, "facilityTypeId", "state_normalized", "address_city"]].copy()
    valid = valid.rename(columns={trust_col: "trust_score"})
    records = valid.to_dict(orient="records")
    return jsonify({"total": len(records), "facilities": records})


@api.route("/api/deserts")
def get_deserts():
    """Medical desert analysis."""
    return jsonify({
        "summary": _state["desert_summary"],
        "by_state": _state["desert_state"][:20],
        "by_pin": _state["desert_pin"][:50],
    })


@api.route("/api/map-data")
def get_map_data():
    """Optimized map data — only coords, trust, and type for 10K markers."""
    df = _state["df"]
    valid = df[df["has_valid_coords"] == True].copy()
    trust_col = "trust_score" if "trust_score" in df.columns else "data_completeness"
    data = []
    for _, r in valid.iterrows():
        data.append([
            round(r["latitude"], 5),
            round(r["longitude"], 5),
            round(r.get(trust_col, 50), 0),
            r.get("facilityTypeId", ""),
            int(r.get("facility_id", 0)),
            str(r.get("name", ""))[:40],
        ])
    return jsonify({"total": len(data), "markers": data})


@api.route("/api/chat", methods=["POST"])
def chat():
    """Agent chat — natural language interface with chain-of-thought."""
    data = request.get_json() or {}
    message = data.get("message", "").strip()
    if not message:
        return jsonify({"error": "Message required"}), 400

    msg_lower = message.lower()
    thoughts = []
    response = ""

    # Route based on intent
    if any(w in msg_lower for w in ["find", "search", "where", "nearest", "hospital", "clinic"]):
        thoughts.append({"agent": "SearchEngine", "action": "Parsing natural language query..."})
        engine = _state["core"]["search"]
        results = engine.search(_state["df"], message, top_n=5)
        thoughts.append({"agent": "SearchEngine", "action": f"Found {results['total_matches']} matches, showing top 5"})
        if results["results"]:
            lines = [f"I found **{results['total_matches']}** facilities matching your query:\n"]
            for i, r in enumerate(results["results"], 1):
                lines.append(f"**{i}. {r['name']}** — {r['city']}, {r['state']}")
                lines.append(f"   Trust: {r['trust_score']}/100 | {r.get('match_reason', '')}")
                if r.get("phone"):
                    lines.append(f"   📞 {r['phone']}")
                lines.append("")
            response = "\n".join(lines)
        else:
            response = "No facilities found matching your query. Try broadening your search."

    elif any(w in msg_lower for w in ["alert", "warning", "critical", "full", "unavailable"]):
        thoughts.append({"agent": "AlertAgent", "action": "Fetching active alerts..."})
        alerts = _state["alerts"][:10]
        thoughts.append({"agent": "AlertAgent", "action": f"Found {len(_state['alerts'])} total alerts"})
        lines = [f"🚨 **{len(_state['alerts'])} Active Alerts** (showing top 10):\n"]
        for a in alerts:
            lines.append(f"- {a['message']}")
            lines.append(f"  *Action: {a['action']}*\n")
        response = "\n".join(lines)

    elif any(w in msg_lower for w in ["desert", "gap", "missing", "underserved"]):
        thoughts.append({"agent": "DesertAnalyzer", "action": "Analyzing medical deserts..."})
        summary = _state["desert_summary"]
        thoughts.append({"agent": "DesertAnalyzer", "action": f"Found {summary['total_desert_zones']} desert zones"})
        lines = [f"🏜️ **Medical Desert Analysis**\n"]
        lines.append(f"- **{summary['high_risk_states']}** high-risk states")
        lines.append(f"- **{summary['desert_pin_zones']}** underserved PIN code zones")
        if summary.get("worst_states"):
            lines.append(f"- Worst states: {', '.join(summary['worst_states'][:5])}")
        response = "\n".join(lines)

    elif any(w in msg_lower for w in ["trust", "score", "reliable", "verify"]):
        thoughts.append({"agent": "TrustScorer", "action": "Analyzing trust scores..."})
        df = _state["df"]
        trust_col = "trust_score" if "trust_score" in df.columns else "data_completeness"
        avg = round(df[trust_col].mean(), 1)
        high = int((df[trust_col] >= 70).sum())
        low = int((df[trust_col] < 30).sum())
        thoughts.append({"agent": "TrustScorer", "action": f"Avg trust: {avg}/100"})
        response = (
            f"🛡️ **Trust Score Overview**\n\n"
            f"- Average trust: **{avg}/100**\n"
            f"- High trust (≥70): **{high}** facilities\n"
            f"- Low trust (<30): **{low}** facilities\n"
            f"- Facilities with contradictions: **{int((df.get('contradiction_count', 0) > 0).sum())}**"
        )

    elif any(w in msg_lower for w in ["predict", "bed", "availability", "load", "rush"]):
        thoughts.append({"agent": "PredictionAgent", "action": "Summarizing predictions..."})
        df = _state["df"]
        total_beds = int(df["predicted_beds_total"].sum())
        free_beds = int(df["predicted_beds_free"].sum())
        high_load = int((df["predicted_load_level"] == "high").sum())
        rush = int((df["emergency_rush_prob"] > 0.7).sum())
        response = (
            f"📈 **Prediction Summary**\n\n"
            f"- Total estimated beds: **{total_beds:,}**\n"
            f"- Free beds now: **{free_beds:,}**\n"
            f"- High-load facilities: **{high_load}**\n"
            f"- Emergency rush zones: **{rush}**"
        )

    else:
        thoughts.append({"agent": "System", "action": "Processing general query..."})
        response = (
            "I can help you with:\n\n"
            "🔍 **Search**: \"Find cardiology hospitals in Mumbai\"\n"
            "🚨 **Alerts**: \"Show critical alerts\"\n"
            "🏜️ **Deserts**: \"Show medical deserts in Bihar\"\n"
            "🛡️ **Trust**: \"What facilities have low trust scores?\"\n"
            "📈 **Predictions**: \"Show bed availability predictions\"\n"
            "🗺️ **Routing**: Use the map to set your location and find nearest facilities"
        )

    return jsonify({"response": response, "chain_of_thought": thoughts})


def _facility_to_dict(row, full=False):
    """Convert a DataFrame row to a JSON-safe dict."""
    import pandas as pd
    trust_col = "trust_score" if "trust_score" in _state["df"].columns else "data_completeness"
    d = {
        "facility_id": int(row.get("facility_id", 0)),
        "name": str(row.get("name", "")),
        "city": str(row.get("address_city", "")),
        "state": str(row.get("state_normalized", "")),
        "pin_code": str(row.get("pin_code", "")) if pd.notna(row.get("pin_code")) else None,
        "facility_type": str(row.get("facilityTypeId", "")),
        "operator_type": str(row.get("operatorTypeId", "")),
        "trust_score": round(float(row.get(trust_col, 50)), 1),
        "latitude": float(row.get("latitude")) if pd.notna(row.get("latitude")) else None,
        "longitude": float(row.get("longitude")) if pd.notna(row.get("longitude")) else None,
        "specialties": row.get("specialties", []) if isinstance(row.get("specialties"), list) else [],
        "phone": str(row.get("officialPhone", "")) if pd.notna(row.get("officialPhone")) else None,
        "beds_free": int(row.get("predicted_beds_free", 0)) if pd.notna(row.get("predicted_beds_free")) else 0,
        "beds_total": int(row.get("predicted_beds_total", 0)) if pd.notna(row.get("predicted_beds_total")) else 0,
        "availability_score": round(float(row.get("availability_score", 50)), 1) if pd.notna(row.get("availability_score")) else 50,
    }
    if full:
        d.update({
            "description": str(row.get("description", "")) if pd.notna(row.get("description")) else "",
            "procedures": row.get("procedure", []) if isinstance(row.get("procedure"), list) else [],
            "equipment": row.get("equipment", []) if isinstance(row.get("equipment"), list) else [],
            "capabilities": row.get("capability", []) if isinstance(row.get("capability"), list) else [],
            "number_doctors": int(row.get("numberDoctors", 0)) if pd.notna(row.get("numberDoctors")) else 0,
            "capacity": int(row.get("capacity", 0)) if pd.notna(row.get("capacity")) else 0,
            "website": str(row.get("officialWebsite", "")) if pd.notna(row.get("officialWebsite")) else None,
            "email": str(row.get("email", "")) if pd.notna(row.get("email")) else None,
            "data_completeness": round(float(row.get("data_completeness", 0)), 1),
            "contradictions": row.get("contradictions", []) if isinstance(row.get("contradictions"), list) else [],
            "predicted_daily_patients": int(row.get("predicted_daily_patients", 0)) if pd.notna(row.get("predicted_daily_patients")) else 0,
            "emergency_rush_prob": round(float(row.get("emergency_rush_prob", 0)), 3) if pd.notna(row.get("emergency_rush_prob")) else 0,
            "occupancy_rate": round(float(row.get("predicted_occupancy_rate", 0)), 3) if pd.notna(row.get("predicted_occupancy_rate")) else 0,
        })
    return d
