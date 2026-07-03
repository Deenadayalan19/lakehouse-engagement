# Workspace Health-Check Report — SAMPLE (regenerate on Day 29 from YOUR workspace)

> Placeholder until Day 29. The committed version must come from a real run —
> panels can smell a fabricated report. Grades below show the intended format.

## Grade summary
| Check | Grade | Finding |
|---|---|---|
| Tag coverage | C | 38% of DBUs untagged — attribution impossible for those |
| Spend trend | B | one 2.3x spike on <date>, traced to <cluster> |
| Query efficiency | B- | top query scans 40x more data than it returns |
| Compute hygiene | D | 2 all-purpose clusters running nightly scheduled ETL |

## Structural recommendations (not just alerts — see ADR-004)
1. Cluster policy: required `team` tag, auto-termination <= 30 min.
2. Migrate scheduled ETL to job clusters.
3. Weekly top-10 query review with the analytics team.
