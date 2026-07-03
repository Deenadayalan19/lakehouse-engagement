"""
Synthetic retail data generator — Northwind Retail.

Generates POS order events as JSON files (for Auto Loader ingestion) and a
customer dimension with PII columns (for masking demos).

THE SKEW KNOB: `heavy_customer_share` routes that fraction of all orders to
just `n_heavy_customers` customers. Set 0.4 and 50 to reproduce the classic
"top 50 customers = 40% of rows" straggler pathology used in 02-perf-lab
and 04-chaos.

Usage (in a Databricks notebook or job):
    from generate import generate_orders, generate_customers
    generate_orders(spark, out_path="/Volumes/<catalog>/<schema>/landing/pos",
                    n_rows=1_000_000, heavy_customer_share=0.4)
"""

import json
import random
import string
import uuid
from datetime import datetime, timedelta

N_STORES = 200
N_CUSTOMERS = 50_000
PRODUCTS = [f"SKU-{i:05d}" for i in range(500)]


def _random_email(i: int) -> str:
    user = "".join(random.choices(string.ascii_lowercase, k=8))
    return f"{user}{i}@example.com"


def generate_customers(spark, out_table: str, n: int = N_CUSTOMERS):
    """Customer dimension WITH PII — the masking demo target (ADR-003)."""
    rows = [
        {
            "customer_id": i,
            "full_name": f"Customer {i}",
            "email": _random_email(i),          # PII
            "phone": f"+44 7{random.randint(100000000, 999999999)}",  # PII
            "loyalty_tier": random.choice(["bronze", "silver", "gold"]),
            "signup_date": (datetime(2020, 1, 1)
                            + timedelta(days=random.randint(0, 2000))).date().isoformat(),
        }
        for i in range(n)
    ]
    df = spark.createDataFrame(rows)
    df.write.mode("overwrite").saveAsTable(out_table)
    return df


def generate_orders(
    spark,
    out_path: str,
    n_rows: int = 1_000_000,
    heavy_customer_share: float = 0.0,   # THE SKEW KNOB. 0.0 = uniform.
    n_heavy_customers: int = 50,
    n_files: int = 50,
    schema_drift: bool = False,          # used by 04-chaos/drills/schema_drift.py
):
    """Write POS order events as JSON files for Auto Loader to discover.

    With schema_drift=True, events gain a new `discount_code` field —
    this is how the chaos drill injects mid-stream schema evolution.
    """
    heavy_ids = list(range(n_heavy_customers))
    per_file = n_rows // n_files
    base_ts = datetime.utcnow()

    def one_event(i: int) -> dict:
        if heavy_customer_share > 0 and random.random() < heavy_customer_share:
            cust = random.choice(heavy_ids)
        else:
            cust = random.randint(0, N_CUSTOMERS - 1)
        evt = {
            "event_id": str(uuid.uuid4()),
            "store_id": random.randint(1, N_STORES),
            "customer_id": cust,
            "sku": random.choice(PRODUCTS),
            "quantity": random.randint(1, 5),
            "unit_price": round(random.uniform(0.5, 120.0), 2),
            "event_ts": (base_ts + timedelta(seconds=i % 86_400)).isoformat(),
        }
        if schema_drift:
            evt["discount_code"] = random.choice(["SUMMER10", "NONE", "VIP"])
        return evt

    # Write via the driver for simplicity at demo scale; at real scale you'd
    # generate distributed. That trade-off is worth SAYING in the demo.
    dbutils = None
    try:
        from pyspark.dbutils import DBUtils  # type: ignore
        dbutils = DBUtils(spark)
    except Exception:
        pass

    counter = 0
    for f in range(n_files):
        lines = "\n".join(json.dumps(one_event(counter + i)) for i in range(per_file))
        counter += per_file
        fname = f"{out_path}/pos_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{f:04d}.json"
        if dbutils:
            dbutils.fs.put(fname, lines, overwrite=True)
        else:  # local testing fallback
            import os
            os.makedirs(out_path, exist_ok=True)
            with open(fname.replace("dbfs:", ""), "w") as fh:
                fh.write(lines)
    return counter
