# Databricks notebook source
# Day 16 — reproduce the straggler.
# Same aggregation as notebook 01, but heavy_customer_share=0.4 / 50 heavy keys.
import sys
sys.path.append("../01-lakehouse-core/data_generator")
from generate import generate_orders
from pyspark.sql import functions as F

# Turn AQE skew handling OFF so the pathology is visible:
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "false")

generate_orders(spark, out_path="/tmp/perf_lab/skewed", n_rows=1_000_000,
                heavy_customer_share=0.4, n_heavy_customers=50)
orders = spark.read.json("/tmp/perf_lab/skewed")

# COMMAND ----------
agg = orders.groupBy("customer_id").agg(F.sum(F.col("quantity")*F.col("unit_price")).alias("spend"))
agg.write.mode("overwrite").format("noop").save()

# Spark UI: reduce stage -> task duration MAX should now dwarf MEDIAN.
# Screenshot it. That picture is worth 5 minutes of interview explanation.
