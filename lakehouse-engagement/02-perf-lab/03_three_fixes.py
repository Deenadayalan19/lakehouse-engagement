# Databricks notebook source
# Day 16 — the same skewed workload, fixed three ways. End with a metrics table.
import sys, time
sys.path.append("../01-lakehouse-core/data_generator")
from pyspark.sql import functions as F

orders = spark.read.json("/tmp/perf_lab/skewed")
small_dim = spark.range(0, 50_000).withColumnRenamed("id", "customer_id") \
    .withColumn("segment", (F.col("customer_id") % 5).cast("string"))

def timed(name, fn):
    t0 = time.time()
    fn()
    dt = round(time.time() - t0, 1)
    print(f"{name}: {dt}s")
    return dt

results = {}

# COMMAND ----------
# FIX 1 — AQE skew join (the platform-native answer; try FIRST at any client)
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "true")
results["aqe"] = timed("AQE skew join", lambda:
    orders.join(small_dim, "customer_id")
          .groupBy("segment").agg(F.sum("unit_price"))
          .write.mode("overwrite").format("noop").save())

# COMMAND ----------
# FIX 2 — manual salting (know it even though AQE usually wins)
spark.conf.set("spark.sql.adaptive.skewJoin.enabled", "false")
SALT = 8
salted_orders = orders.withColumn("salt", (F.rand()*SALT).cast("int"))
salted_dim = small_dim.crossJoin(spark.range(SALT).withColumnRenamed("id","salt"))
results["salting"] = timed("Manual salting", lambda:
    salted_orders.join(salted_dim, ["customer_id","salt"])
          .groupBy("segment").agg(F.sum("unit_price"))
          .write.mode("overwrite").format("noop").save())

# COMMAND ----------
# FIX 3 — heavy-key isolation (the ONLY lever for ordered windows)
heavy = orders.filter("customer_id < 50")
rest  = orders.filter("customer_id >= 50")
results["isolation"] = timed("Heavy-key isolation", lambda:
    heavy.join(small_dim, "customer_id").unionByName(
        rest.join(small_dim, "customer_id"))
          .groupBy("segment").agg(F.sum("unit_price"))
          .write.mode("overwrite").format("noop").save())

# COMMAND ----------
print(results)
# FINAL CELL (markdown, fill by hand): a table — fix | runtime | shuffle MB |
# max/median task ratio | when to use it. That table is your interview artifact.
