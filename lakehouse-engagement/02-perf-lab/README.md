# 02 — Performance Lab

Reproducible Spark pathologies with before/after metrics. Built incrementally
during study Weeks 1–3 (Days 5, 11, 16 of the plan). Each notebook is a
symptom → diagnosis → fix runbook.

| Notebook | Pathology | Fixes demonstrated |
|---|---|---|
| 01_shuffle_anatomy | none — instrumentation baseline | read the Spark UI: exchange, shuffle bytes, spill |
| 02_skew_pathology | top-50 customers = 40% of rows | observe the straggler (max ≫ median task time) |
| 03_three_fixes | same skew | AQE skew join vs. manual salting vs. heavy-key isolation, metrics table |
| 04_more_pathologies | over-partitioning, broadcast OOM, window trap | coalesce/AQE, size checks, key isolation |

**Rule:** every claim gets a number from YOUR run. The comparison table at the
end of 03 is the artifact you show in the live-coding round.
