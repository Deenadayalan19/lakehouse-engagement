"""Chaos / resilience accelerator: deploy day-2 failure drills.

Each drill deliberately breaks something in an ISOLATED scratch schema so the
team can practise detection and recovery without risking client tables. Drills
are deployed only — never auto-run — so triggering a failure is always a
conscious act by the operator.
"""
from __future__ import annotations

from ..engagement.model import Engagement, Resource
from .base import Blueprint, register

_SCHEMA_DRIFT = '''# Databricks notebook source
# MAGIC %md
# MAGIC # Drill: schema drift
# MAGIC Simulates an upstream adding a column, then shows safe recovery.
# MAGIC Operates only on a scratch table - client data is untouched.
scratch = "main.ps_platform_scratch"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {scratch}")
spark.sql(f"CREATE OR REPLACE TABLE {scratch}.orders AS SELECT 1 id, 10.0 amount")

# --- inject drift: upstream adds an unexpected column ---
spark.sql(f"INSERT INTO {scratch}.orders SELECT 2 id, 20.0 amount")
spark.sql(f"ALTER TABLE {scratch}.orders ADD COLUMN currency STRING")
print("Detection: compare current schema to the expected contract.")
spark.sql(f"DESCRIBE {scratch}.orders").show()
# --- recovery: evolve intentionally or reject the batch (your runbook decides) ---
'''

_MALFORMED_FLOOD = '''# Databricks notebook source
# MAGIC %md
# MAGIC # Drill: malformed-record flood
# MAGIC Simulates a burst of bad rows and quarantines them instead of failing.
scratch = "main.ps_platform_scratch"
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {scratch}")
raw = spark.createDataFrame(
    [("1","10.0"),("2","oops"),("3","20.0"),("4","")],
    ["id","amount"])

from pyspark.sql import functions as F
typed = raw.withColumn("amount_num", F.col("amount").cast("double"))
good = typed.filter(F.col("amount_num").isNotNull())
quarantine = typed.filter(F.col("amount_num").isNull())
print("good rows:", good.count(), " quarantined:", quarantine.count())
quarantine.show()
# Recovery: alert on quarantine rate, replay after upstream fix.
'''


class ChaosDrills(Blueprint):
    name = "chaos_drills"

    def resources(self, e: Engagement) -> list[Resource]:
        base = f"/Shared/ps_platform/{e.slug}/chaos"
        return [
            Resource("deploy_notebook", f"notebook:{base}/schema_drift",
                     {"path": f"{base}/schema_drift", "source": _SCHEMA_DRIFT},
                     "Practise detecting/recovering from upstream schema drift"),
            Resource("deploy_notebook", f"notebook:{base}/malformed_flood",
                     {"path": f"{base}/malformed_flood", "source": _MALFORMED_FLOOD},
                     "Practise quarantining a flood of malformed records"),
        ]


register(ChaosDrills())
