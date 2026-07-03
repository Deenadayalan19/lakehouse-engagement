# Databricks notebook source
# Day 5 — Shuffle anatomy baseline.
# Goal: run one wide aggregation, then FIND everything in the Spark UI:
#   - the Exchange in the physical plan
#   - shuffle write bytes (map side) / shuffle read bytes (reduce side)
#   - task duration distribution (min / median / max)
#   - spill (memory) / spill (disk) — should be ~0 here; that's the baseline

import sys
sys.path.append("../01-lakehouse-core/data_generator")

from pyspark.sql import functions as F

# COMMAND ----------
# Uniform data first — no skew knob. 1M rows is enough to see structure.
from generate import generate_orders
generate_orders(spark, out_path="/tmp/perf_lab/uniform", n_rows=1_000_000,
                heavy_customer_share=0.0)

orders = spark.read.json("/tmp/perf_lab/uniform")

# COMMAND ----------
# The wide transformation under study:
agg = orders.groupBy("customer_id").agg(
    F.sum(F.col("quantity") * F.col("unit_price")).alias("total_spend"),
    F.count("*").alias("n_orders"),
)
agg.explain(mode="formatted")   # find the Exchange BEFORE running
agg.write.mode("overwrite").format("noop").save()  # force execution, no output cost

# COMMAND ----------
# NOW: open Spark UI -> SQL/DataFrame tab -> this query.
# Record in a markdown cell: shuffle write MB, shuffle read MB,
# number of tasks in the reduce stage, max vs median task time.
# These numbers are your baseline for notebook 02.
