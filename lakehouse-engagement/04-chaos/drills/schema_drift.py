# CHAOS DRILL 1 — schema drift injection (Day 31)
# Drops a batch of POS files containing a NEW column (discount_code) into the
# landing path while the pipeline is running.
import sys
sys.path.append("../../01-lakehouse-core/data_generator")
from generate import generate_orders

generate_orders(spark,
                out_path="/Volumes/northwind_dev/landing/pos",
                n_rows=50_000, n_files=5,
                schema_drift=True)      # <- the injection
print("Drift injected. Now: watch the pipeline. What happens depends on")
print("cloudFiles.schemaEvolutionMode — addNewColumns vs rescue behave")
print("differently. Document BOTH runs in the runbook.")
