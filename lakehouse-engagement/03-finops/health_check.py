# Databricks notebook source
# Workspace Health-Check Scanner (Day 29) — the PS week-one artifact.
# Scans system tables, emits a graded markdown report. Commit the output
# as sample_report.md — in interviews you OPEN the report, not describe it.
#
# NOTE: system table names/columns evolve. Verify each against current docs
# (system.billing.usage, system.compute.clusters, system.query.history) and
# adjust — the DIAGNOSTIC LOGIC is the deliverable, not the exact schema.

from pyspark.sql import functions as F

findings = []

# COMMAND ----------
# CHECK 1 — untagged compute (attribution prerequisite; ADR-004)
usage = spark.table("system.billing.usage")
untagged = (usage
    .filter(F.col("usage_date") >= F.date_sub(F.current_date(), 30))
    .withColumn("has_team_tag", F.col("custom_tags").getItem("team").isNotNull())
    .groupBy("has_team_tag").agg(F.sum("usage_quantity").alias("dbus")))
findings.append(("Untagged DBU share (30d)", untagged))

# COMMAND ----------
# CHECK 2 — spend vs 7-day baseline (the runaway detector)
daily = (usage.groupBy("usage_date").agg(F.sum("usage_quantity").alias("dbus"))
              .orderBy("usage_date"))
findings.append(("Daily DBU trend — eyeball >2x jumps", daily))

# COMMAND ----------
# CHECK 3 — most expensive queries (fastest credibility win at a client)
try:
    qh = spark.table("system.query.history")
    top = (qh.orderBy(F.col("total_duration_ms").desc())
             .select("statement_text", "total_duration_ms", "executed_by")
             .limit(10))
    findings.append(("Top-10 longest queries", top))
except Exception as e:
    findings.append(("query.history unavailable on this tier", None))

# COMMAND ----------
# CHECK 4 — all-purpose clusters running scheduled work (structural cost bug)
# Join system.compute.clusters to job run history; flag scheduled jobs on
# all-purpose compute. TODO Day 29: implement per current system table schema.

# COMMAND ----------
# EMIT the graded report
lines = ["# Workspace Health-Check Report", ""]
for title, df in findings:
    lines.append(f"## {title}")
    if df is not None:
        lines.append("```")
        lines.append(df._jdf.showString(20, 40, False))
        lines.append("```")
    lines.append("")
report = "\n".join(lines)
print(report)
# dbutils.fs.put("/tmp/health_check_report.md", report, overwrite=True)
