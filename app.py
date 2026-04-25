"""
AarogyaNet — Multi-Agent Healthcare Intelligence System
=======================================================
Flask entry point. Loads data, runs all agents, starts the server.
"""

import time
from flask import Flask, send_from_directory
from flask_cors import CORS
from config import HOST, PORT, DEBUG

# ── Create Flask App ──────────────────────────────────────────────────────────
app = Flask(__name__, static_folder="static", static_url_path="/static")
CORS(app)


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/health")
def health():
    return {"status": "ok", "service": "AarogyaNet"}


def initialize():
    """Run all agents and prepare data."""
    from data.loader import load_dataset
    from agents.data_cleaning_agent import DataCleaningAgent
    from agents.prediction_agent import PredictionAgent
    from agents.routing_agent import RoutingAgent
    from agents.alert_agent import AlertAgent
    from core.trust_scorer import TrustScorer
    from core.desert_analyzer import DesertAnalyzer
    from core.search_engine import SearchEngine
    from api.routes import api, init_api

    t0 = time.time()
    print("\n" + "=" * 60)
    print("  AarogyaNet — Multi-Agent Healthcare Intelligence System")
    print("  Serving 1.4 Billion Lives")
    print("=" * 60 + "\n")

    # 1. Load data
    df = load_dataset()

    # 2. Agent 1: Data Cleaning
    print("\n--- Agent 1: Data Cleaning ---")
    cleaner = DataCleaningAgent()
    df, clean_report = cleaner.run(df)
    print(f"    Cleaned: {clean_report['records_cleaned']} records")
    print(f"    Missing values filled: {clean_report['missing_values_filled']}")
    print(f"    Critical flags: {clean_report['critical_flags']}")

    # 3. Core: Trust Scorer
    print("\n--- Core: Trust Scorer ---")
    scorer = TrustScorer()
    df = scorer.run(df)

    # 4. Agent 2: Prediction
    print("\n--- Agent 2: Prediction ---")
    predictor = PredictionAgent()
    df, pred_report = predictor.run(df)
    print(f"    High-load facilities: {pred_report['high_load']}")
    print(f"    Emergency rush zones: {pred_report['rush_zones']}")

    # 5. Agent 3: Routing (initialized, used on-demand)
    router = RoutingAgent()

    # 6. Agent 4: Alerts
    print("\n--- Agent 4: Alert ---")
    alerter = AlertAgent()
    alerts = alerter.run(df)

    # 7. Core: Desert Analysis
    print("\n--- Core: Desert Analyzer ---")
    desert = DesertAnalyzer()
    state_deserts, pin_deserts, desert_summary = desert.run(df)

    # 8. Search engine
    search = SearchEngine()

    elapsed = round(time.time() - t0, 1)
    print(f"\n{'=' * 60}")
    print(f"  [OK] All agents initialized in {elapsed}s")
    print(f"  [DATA] {len(df)} facilities processed")
    print(f"  [ALERT] {len(alerts)} alerts generated")
    print(f"  [DESERT] {desert_summary['total_desert_zones']} desert zones identified")
    print(f"  [SERVER] Starting at http://localhost:{PORT}")
    print(f"{'=' * 60}\n")

    # Register API
    init_api(
        df=df,
        agents={"cleaning": cleaner, "prediction": predictor, "routing": router, "alert": alerter},
        core={"trust": scorer, "desert": desert, "search": search},
        alerts_data=alerts,
        desert_data=(state_deserts, pin_deserts, desert_summary),
    )
    app.register_blueprint(api)


if __name__ == "__main__":
    initialize()
    app.run(host=HOST, port=PORT, debug=DEBUG)
