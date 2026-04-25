# Databricks notebook source
# MAGIC %md
# MAGIC # AarogyaNet — Step 3: Vector Search Index
# MAGIC Build Mosaic AI Vector Search index for semantic facility search.

# COMMAND ----------

from databricks.vector_search.client import VectorSearchClient

vsc = VectorSearchClient()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Create Vector Search Endpoint

# COMMAND ----------

try:
    vsc.create_endpoint(name="aarogya_vs_endpoint", endpoint_type="STANDARD")
    print("Endpoint created")
except Exception as e:
    print(f"Endpoint may already exist: {e}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Prepare search text column

# COMMAND ----------

from pyspark.sql import functions as F

df = spark.table("aarogya_net.healthcare.facilities_processed")

# Combine text fields for embedding
df_search = df.withColumn("search_text",
    F.concat_ws(" ",
        F.col("name"),
        F.col("description"),
        F.col("address_city"),
        F.col("address_stateOrRegion"),
        F.col("facilityTypeId")
    )
)

df_search.write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("aarogya_net.healthcare.facilities_searchable")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Create Delta Sync Vector Search Index

# COMMAND ----------

index = vsc.create_delta_sync_index(
    endpoint_name="aarogya_vs_endpoint",
    source_table_name="aarogya_net.healthcare.facilities_searchable",
    index_name="aarogya_net.healthcare.facility_index",
    pipeline_type="TRIGGERED",
    primary_key="facility_id",
    embedding_source_column="search_text",
    embedding_model_endpoint_name="databricks-bge-large-en"
)

print("Vector Search index created!")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Test semantic search

# COMMAND ----------

import time
time.sleep(30)  # Wait for index sync

results = index.similarity_search(
    query_text="emergency appendectomy rural Bihar",
    columns=["name", "address_city", "address_stateOrRegion", "facilityTypeId", "trust_score"],
    num_results=5
)

for r in results.get("result", {}).get("data_array", []):
    print(r)
