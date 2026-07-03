# Databricks notebook source
# Day 17+ — three more classics. Each: reproduce -> observe in UI -> fix.

from pyspark.sql import functions as F, Window

# COMMAND ----------
# PATHOLOGY A: over-partitioning — 200 shuffle partitions on tiny data.
spark.conf.set("spark.sql.adaptive.coalescePartitions.enabled", "false")
tiny = spark.range(10_000).withColumn("k", F.col("id") % 10)
tiny.groupBy("k").count().write.mode("overwrite").format("noop").save()
# UI: hundreds of sub-second tasks. Fix: re-enable AQE coalescing; observe again.

# COMMAND ----------
# PATHOLOGY B: broadcast misjudgment (DEMO SAFELY on a small cluster —
# use a moderately large build side and watch driver memory in Metrics).
# Point to make: the driver materializes the broadcast FIRST.

# COMMAND ----------
# PATHOLOGY C: the window trap — salting does NOT apply here.
orders = spark.read.json("/tmp/perf_lab/skewed")
w = Window.partitionBy("customer_id").orderBy("event_ts")
running = orders.withColumn("running", F.sum(F.col("unit_price")).over(w))
running.write.mode("overwrite").format("noop").save()
# The 50 heavy customers each land in ONE task — order matters within the
# partition, so you cannot salt. Fix: isolate heavy keys, process, union.
