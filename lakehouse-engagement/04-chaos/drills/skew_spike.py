# CHAOS DRILL 4 — heavy-key surge (Day 32)
# Simulates a flash-sale: one customer segment suddenly dominates the stream.
import sys
sys.path.append("../../01-lakehouse-core/data_generator")
from generate import generate_orders

generate_orders(spark,
                out_path="/Volumes/northwind_dev/landing/pos",
                n_rows=500_000, n_files=10,
                heavy_customer_share=0.6, n_heavy_customers=5)
print("Spike injected. Watch pipeline latency + the Spark UI straggler.")
print("Runbook question: which perf-lab fix applies INSIDE a DLT pipeline,")
print("and which knobs do you actually have vs. hand-rolled streaming?")
