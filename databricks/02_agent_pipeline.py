# Databricks notebook source
# MAGIC %md
# MAGIC # AarogyaNet — Step 2: Agent Pipeline
# MAGIC Run all 4 agents with MLflow 3 tracing for observability.

# COMMAND ----------

# MAGIC %pip install mlflow>=3.0

# COMMAND ----------

import mlflow
import json
from pyspark.sql import functions as F

mlflow.set_experiment("/AarogyaNet/agent_pipeline")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Load cleaned data from Delta

# COMMAND ----------

df = spark.table("aarogya_net.healthcare.facilities_raw").toPandas()
print(f"Loaded {len(df)} facilities from Delta Lake")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Run Agent Pipeline with MLflow Tracing

# COMMAND ----------

import sys
sys.path.append("/Workspace/Users/your-email/AarogyaNet/")

from agents.data_cleaning_agent import DataCleaningAgent
from agents.prediction_agent import PredictionAgent
from agents.alert_agent import AlertAgent
from core.trust_scorer import TrustScorer
from core.desert_analyzer import DesertAnalyzer

# COMMAND ----------

with mlflow.start_run(run_name="aarogya_full_pipeline") as run:

    # Agent 1: Data Cleaning
    with mlflow.start_span(name="DataCleaningAgent") as span:
        cleaner = DataCleaningAgent()
        df, clean_report = cleaner.run(df)
        span.set_attributes({"records_cleaned": clean_report["records_cleaned"],
                            "missing_filled": clean_report["missing_values_filled"]})
        mlflow.log_metrics({"records_cleaned": clean_report["records_cleaned"],
                           "missing_values_filled": clean_report["missing_values_filled"],
                           "critical_flags": clean_report["critical_flags"]})

    # Trust Scorer
    with mlflow.start_span(name="TrustScorer") as span:
        scorer = TrustScorer()
        df = scorer.run(df)
        avg_trust = round(df["trust_score"].mean(), 1)
        span.set_attributes({"avg_trust": avg_trust})
        mlflow.log_metric("avg_trust_score", avg_trust)

    # Agent 2: Prediction
    with mlflow.start_span(name="PredictionAgent") as span:
        predictor = PredictionAgent()
        df, pred_report = predictor.run(df)
        span.set_attributes(pred_report)
        mlflow.log_metrics(pred_report)

    # Agent 4: Alerts
    with mlflow.start_span(name="AlertAgent") as span:
        alerter = AlertAgent()
        alerts = alerter.run(df)
        span.set_attributes({"total_alerts": len(alerts),
                            "critical": sum(1 for a in alerts if a["severity"] == "critical")})
        mlflow.log_metric("total_alerts", len(alerts))

    # Desert Analysis
    with mlflow.start_span(name="DesertAnalyzer") as span:
        desert = DesertAnalyzer()
        states, pins, summary = desert.run(df)
        span.set_attributes(summary)
        mlflow.log_metric("desert_zones", summary["total_desert_zones"])

    # Log artifacts
    mlflow.log_dict(clean_report, "cleaning_report.json")
    mlflow.log_dict(pred_report, "prediction_report.json")
    mlflow.log_dict(summary, "desert_summary.json")
    mlflow.log_dict(alerts[:50], "sample_alerts.json")

    print(f"Pipeline complete. MLflow run ID: {run.info.run_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Save processed data back to Delta

# COMMAND ----------

spark_df = spark.createDataFrame(df.drop(columns=["critical_flags", "contradictions"], errors="ignore"))
spark_df.write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("aarogya_net.healthcare.facilities_processed")

print("Processed data saved to Delta Lake")
