"""Bronze ingestion — Auto Loader over the POS landing path.

Standalone version for study/debugging. In the deployed bundle, ingestion
is defined declaratively inside dlt_pipeline/pipeline.py — this file exists
so you can run and INSPECT Auto Loader behavior directly (Day 23), including
schema evolution and the _rescued_data column.
"""

LANDING = "/Volumes/northwind_dev/landing/pos"          # match databricks.yml
SCHEMA_LOC = "/Volumes/northwind_dev/landing/_schema/pos"
CHECKPOINT = "/Volumes/northwind_dev/landing/_checkpoints/bronze_pos"
TARGET = "northwind_dev.bronze.pos_events"

def start_bronze_stream(spark):
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaLocation", SCHEMA_LOC)
        # Day 31 chaos drill flips between these two — know both behaviors:
        .option("cloudFiles.schemaEvolutionMode", "addNewColumns")
        # .option("cloudFiles.schemaEvolutionMode", "rescue")
        .load(LANDING)
        .writeStream
        .option("checkpointLocation", CHECKPOINT)
        .trigger(availableNow=True)   # drain-and-stop: the modern batch-over-streaming pattern
        .toTable(TARGET)
    )
