# Databricks notebook source
# MAGIC %md
# MAGIC # AarogyaNet — Step 1: Data Ingestion
# MAGIC Load the 10K India facility dataset into Delta Lake with schema validation.

# COMMAND ----------

import pandas as pd
from pyspark.sql import functions as F
from pyspark.sql.types import *

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Load CSV into Spark DataFrame

# COMMAND ----------

# Upload VF_Hackathon_Dataset_India_Large.csv to DBFS first, then:
df = spark.read.format("csv") \
    .option("header", "true") \
    .option("inferSchema", "true") \
    .option("multiLine", "true") \
    .load("/FileStore/tables/VF_Hackathon_Dataset_India_Large.csv")

print(f"Loaded {df.count()} rows, {len(df.columns)} columns")
df.printSchema()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Data Quality Checks

# COMMAND ----------

# Check nulls per column
from pyspark.sql.functions import col, count, when, isnan

null_counts = df.select([
    count(when(col(c).isNull() | (col(c) == ""), c)).alias(c)
    for c in df.columns
])
null_counts.show(vertical=True)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Save as Delta Table in Unity Catalog

# COMMAND ----------

# Create catalog and schema if needed
spark.sql("CREATE CATALOG IF NOT EXISTS aarogya_net")
spark.sql("CREATE SCHEMA IF NOT EXISTS aarogya_net.healthcare")

# Write to Delta
df.write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("aarogya_net.healthcare.facilities_raw")

print("Saved to aarogya_net.healthcare.facilities_raw")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Validate the saved table

# COMMAND ----------

validated = spark.table("aarogya_net.healthcare.facilities_raw")
print(f"Rows: {validated.count()}")
validated.select("name", "address_city", "address_stateOrRegion", "facilityTypeId", "latitude", "longitude").show(10)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Tag sensitive fields for governance
# MAGIC Use Unity Catalog column tags for PII and sensitivity.

# COMMAND ----------

spark.sql("""
    ALTER TABLE aarogya_net.healthcare.facilities_raw
    ALTER COLUMN phone_numbers SET TAGS ('pii' = 'true', 'sensitivity' = 'high')
""")
spark.sql("""
    ALTER TABLE aarogya_net.healthcare.facilities_raw
    ALTER COLUMN email SET TAGS ('pii' = 'true', 'sensitivity' = 'high')
""")
spark.sql("""
    ALTER TABLE aarogya_net.healthcare.facilities_raw
    ALTER COLUMN officialPhone SET TAGS ('pii' = 'true', 'sensitivity' = 'high')
""")
print("PII tags applied via Unity Catalog")
