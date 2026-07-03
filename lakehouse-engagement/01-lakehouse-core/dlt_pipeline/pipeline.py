"""Northwind DLT pipeline — Bronze -> Silver (expectations) -> Gold.

Quality gates live at SILVER (see runbook + ADR-002): bad bronze records are
quarantined, never propagated. Gold is the SLA-bearing layer.
"""
import dlt
from pyspark.sql import functions as F

LANDING = spark.conf.get("landing_path", "/Volumes/northwind_dev/landing/pos")

# ---------- BRONZE: raw, append-only, schema-tolerant ----------
@dlt.table(comment="Raw POS events, source fidelity preserved for replay")
def bronze_pos_events():
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
        .load(LANDING)
    )

# ---------- SILVER: conformed + quality-gated ----------
@dlt.table(comment="Conformed POS events; malformed records dropped and tracked")
@dlt.expect_or_drop("valid_event_id", "event_id IS NOT NULL")
@dlt.expect_or_drop("valid_customer", "customer_id IS NOT NULL AND customer_id >= 0")
@dlt.expect_or_drop("positive_amount", "quantity > 0 AND unit_price > 0")
@dlt.expect("known_store", "store_id BETWEEN 1 AND 200")   # warn-only: tracked, not dropped
def silver_pos_events():
    return (
        dlt.read_stream("bronze_pos_events")
        .withColumn("amount", F.col("quantity") * F.col("unit_price"))
        .withColumn("event_ts", F.to_timestamp("event_ts"))
        # Streaming dedup needs a watermark to bound state — interview point:
        .withWatermark("event_ts", "30 minutes")
        .dropDuplicates(["event_id"])
    )

# ---------- GOLD: SLA-bearing aggregates ----------
@dlt.table(comment="Store-level daily sales — dashboard source (15-min SLA)")
def gold_store_daily_sales():
    return (
        dlt.read("silver_pos_events")
        .groupBy("store_id", F.to_date("event_ts").alias("sales_date"))
        .agg(
            F.sum("amount").alias("revenue"),
            F.countDistinct("event_id").alias("transactions"),
            F.countDistinct("customer_id").alias("unique_customers"),
        )
    )

@dlt.table(comment="Customer daily spend — feeds loyalty analytics")
def gold_customer_daily_spend():
    return (
        dlt.read("silver_pos_events")
        .groupBy("customer_id", F.to_date("event_ts").alias("sales_date"))
        .agg(F.sum("amount").alias("spend"))
    )
