# CHAOS DRILL 2 — malformed record flood (Day 31)
# Writes files with nulls/negatives/garbage to test the Silver expectations.
import json, random, uuid

bad = [json.dumps({
    "event_id": None if i % 3 == 0 else str(uuid.uuid4()),
    "store_id": random.choice([999, -1, None]),
    "customer_id": None,
    "quantity": -5,
    "unit_price": "not_a_number" if i % 4 == 0 else -1.0,
    "event_ts": "garbage",
}) for i in range(10_000)]

dbutils.fs.put("/Volumes/northwind_dev/landing/pos/chaos_malformed_0001.json",
               "\n".join(bad), overwrite=True)
print("Flood injected. Expectations at Silver should drop these — verify the")
print("expectation metrics in the pipeline UI, then check gold_store_daily_sales")
print("is UNAFFECTED. That is the blast-radius contract, demonstrated.")
