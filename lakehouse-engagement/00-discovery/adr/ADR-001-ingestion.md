# ADR-001: Auto Loader for POS file ingestion

Status: accepted
Date: <fill on Day 23>

## Context
POS events land as JSON files, continuously, from 200 stores. The team must
not manage file-tracking state by hand. Nightly ERP arrives as batch extracts.

## Options considered
a) Auto Loader (cloudFiles) streaming into Bronze
b) Scheduled COPY INTO batches
c) Direct stream from a message bus (no bus exists today)

## Decision
(a) Auto Loader for POS; batch job for the nightly ERP extract.

## Why
<YOUR reasoning here — write this yourself on Day 23. Consider: incremental
file discovery, schema evolution/rescue, exactly-once into Delta, and what
the 15-min SLA actually requires. Then defend why NOT (b) and (c).>

## Trade-offs accepted
<fill: e.g. what does availableNow vs continuous mean for cost vs freshness?>

## Revisit when
<fill: e.g. a message bus is introduced; sub-minute SLAs appear>
