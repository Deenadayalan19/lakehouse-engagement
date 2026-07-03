# Lakehouse Engagement — Northwind Retail (Simulated PS Engagement)

> A simulated Databricks Professional Services engagement, built end-to-end:
> discovery → SOW → architecture decisions (ADRs) → one-command deploy →
> day-2 operations (chaos drills + runbooks) → FinOps → governed AI access.

**This is not a portfolio of code. It is a portfolio of decisions.**
Every major choice has an Architecture Decision Record in
[`00-discovery/adr/`](00-discovery/adr/). The code shows *what* was built;
the ADRs show *why* — and why not the alternatives.

---

## The engagement at a glance

| | |
|---|---|
| **Client (fictional)** | Northwind Retail — 200 stores, POS event stream, nightly ERP batch |
| **Goal** | BI dashboards ≤15 min fresh, PII governed, operable by a 3-person data team |
| **Approach** | Medallion on Delta, DLT pipeline with expectations, Unity Catalog governance, DABs CI/CD |
| **Day-2 story** | Chaos drills + recovery runbooks in [`04-chaos/`](04-chaos/) |
| **FinOps** | Workspace health-check + cost anomaly alerting in [`03-finops/`](03-finops/) |
| **AI layer** | Natural-language access to Gold via Genie/MCP + a client-simulator agent in [`05-agent/`](05-agent/) |

## Quickstart (one command)

```bash
# prerequisites: databricks CLI configured against your workspace
cd 01-lakehouse-core
databricks bundle validate
databricks bundle deploy -t dev
databricks bundle run northwind_pipeline -t dev
```

## Repo map

```
00-discovery/     client brief, SOW, and all ADRs   ← start reading here
01-lakehouse-core/  DABs bundle: generator → Auto Loader → Bronze → DLT → Silver → Gold
02-perf-lab/        reproducible Spark pathologies + three fixes, with metrics
03-finops/          workspace health-check scanner + cost anomaly alert job
04-chaos/           break-it-yourself drills, each paired with a recovery runbook
05-agent/           Genie/MCP layer + an agent that attacks this architecture
```

## Demo path (5 minutes)

1. **Frame (30s):** simulated PS engagement — brief, SOW, ADRs, build, day-2 ops.
2. **Deploy + spine (90s):** bundle deploy; walk Bronze→Silver→Gold; name the ADR-002 trade-off.
3. **Day 2 (90s):** run the schema-drift chaos drill; show the pipeline surviving + the runbook.
4. **FinOps (45s):** open `03-finops/sample_report.md`.
5. **Agent (45s):** ask the Gold layer a question in English; mention the client-simulator transcript.

## Honest limitations

- Synthetic data, single-workspace scale — patterns are production-shaped, volumes are not.
- Built on Databricks Free Edition; where a feature wasn't available on that tier
  (e.g. Genie), the ADR documents the substitution.

---
*Built as interview preparation for a Resident Solutions Architect / Forward
Deployed Engineer role — structured the way a real engagement deliverable would be.*
