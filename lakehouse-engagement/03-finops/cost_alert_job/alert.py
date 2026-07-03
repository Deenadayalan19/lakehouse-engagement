# Cost anomaly alert (Day 30) — baseline-vs-today, deployed via the bundle.
# ADR-004: this is the SAFETY NET; cluster policies are the actual fix.
from pyspark.sql import functions as F

THRESHOLD = 2.0  # x baseline

usage = spark.table("system.billing.usage")
daily = usage.groupBy("usage_date").agg(F.sum("usage_quantity").alias("dbus"))

baseline = (daily.filter(F.col("usage_date").between(
                F.date_sub(F.current_date(), 8), F.date_sub(F.current_date(), 1)))
            .agg(F.avg("dbus")).first()[0]) or 0.0
today = (daily.filter(F.col("usage_date") == F.current_date())
         .agg(F.sum("dbus")).first()[0]) or 0.0

if baseline and today > THRESHOLD * baseline:
    msg = f"COST ALERT: today {today:.0f} DBUs vs 7d baseline {baseline:.0f} (> {THRESHOLD}x)"
    print(msg)
    raise Exception(msg)   # failing the task triggers the job's notification config
print(f"OK: today {today:.0f} vs baseline {baseline:.0f}")
