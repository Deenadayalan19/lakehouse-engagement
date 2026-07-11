"""Performance lab accelerator: deploy diagnosis + fix notebooks.

Encodes the PS-standard "prove the pathology, then prove the fix" approach.
The notebooks are deployed for a consultant to run interactively during a
tuning session; they are not auto-run (they exist to be explored + measured).
"""
from __future__ import annotations

from ..engagement.model import Engagement, Resource
from .base import Blueprint, register

_DIAGNOSIS = '''# Databricks notebook source
# MAGIC %md
# MAGIC # Perf diagnosis - shuffle & skew
# MAGIC Deployed by ps_platform :: perf_lab. Run cell-by-cell and read the
# MAGIC Spark UI stage timeline to see the pathology before applying a fix.
import pyspark.sql.functions as F

trips = spark.table("samples.nyctaxi.trips")

# A wide aggregation forces a shuffle; a hot key creates skew.
skewed = (trips
    .withColumn("route", F.concat_ws("-", "pickup_zip", "dropoff_zip"))
    .groupBy("route")
    .agg(F.count("*").alias("n"), F.avg("fare_amount").alias("avg_fare")))

skewed.orderBy(F.desc("n")).show(10, truncate=False)
print("Look at the Spark UI: one task should dominate (skew).")
'''

_FIXES = '''# Databricks notebook source
# MAGIC %md
# MAGIC # Perf fixes - AQE, skew hints, salting
# MAGIC Three levers to remove the skew shown in the diagnosis notebook.
import pyspark.sql.functions as F

# 1) Adaptive Query Execution handles skew joins automatically.
spark.conf.set("spark.sql.adaptive.enabled", True)
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", True)

trips = spark.table("samples.nyctaxi.trips")

# 2) Salting spreads a hot key across N buckets before aggregation.
N = 8
salted = (trips
    .withColumn("route", F.concat_ws("-", "pickup_zip", "dropoff_zip"))
    .withColumn("salt", (F.rand() * N).cast("int")))

partial = salted.groupBy("route", "salt").agg(F.count("*").alias("n"))
result = partial.groupBy("route").agg(F.sum("n").alias("n"))
result.orderBy(F.desc("n")).show(10, truncate=False)
print("Re-check the Spark UI: task times should now be balanced.")
'''


class PerfLab(Blueprint):
    name = "perf_lab"

    def resources(self, e: Engagement) -> list[Resource]:
        base = f"/Shared/ps_platform/{e.slug}/perf"
        return [
            Resource("deploy_notebook", f"notebook:{base}/01_diagnosis",
                     {"path": f"{base}/01_diagnosis", "source": _DIAGNOSIS},
                     "Reproducible shuffle/skew pathology with Spark-UI evidence"),
            Resource("deploy_notebook", f"notebook:{base}/02_fixes",
                     {"path": f"{base}/02_fixes", "source": _FIXES},
                     "AQE, skew hints and salting fixes with before/after metrics"),
        ]


register(PerfLab())
