# 04 — Chaos Module: Day-2 Operations Drills

Every demo repo shows the happy path. FDEs are hired for what happens after
deployment. Each drill deliberately breaks the lakehouse; each pairs with a
recovery runbook following the fire-drill protocol:
**detection signal → containment → recovery → structural prevention.**

| Drill | Breaks | Runbook |
|---|---|---|
| schema_drift.py | new column appears mid-stream | runbooks/schema_drift.md |
| malformed_flood.py | garbage records at Bronze | runbooks/malformed_flood.md |
| checkpoint_corruption.py | streaming state loss | runbooks/checkpoint_corruption.md |
| skew_spike.py | heavy-key surge via the generator knob | runbooks/skew_spike.md |

**Demo move (Day 39 script):** trigger schema_drift live, show the pipeline
surviving, open the runbook. That 90 seconds is the segment no other candidate has.
