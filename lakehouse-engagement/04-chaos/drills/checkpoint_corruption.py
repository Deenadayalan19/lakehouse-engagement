# CHAOS DRILL 3 — checkpoint loss (Day 32)
# DESTRUCTIVE by design — run only against the standalone ingestion stream
# (01-lakehouse-core/ingestion), never against the DLT pipeline's managed state.
#
# 1. Stop the standalone bronze stream.
# 2. Delete its checkpoint directory:
#    dbutils.fs.rm("/Volumes/northwind_dev/landing/_checkpoints/bronze_pos", True)
# 3. Restart the stream. Observe: what gets reprocessed? Are there duplicates
#    in the target? Why / why not (idempotency vs offsets)?
# 4. Answer in the runbook: when is deleting a checkpoint EVER the right call,
#    and what must you decide first (reprocess window, dedup strategy)?
print("Read the steps in this file — this drill is manual on purpose.")
print("Understanding WHY each step hurts is the deliverable.")
