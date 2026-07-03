# ADR-002: DLT (Lakeflow Declarative Pipelines) over hand-rolled Structured Streaming

Status: accepted
Date: <fill on Day 24>

## Context
3-person team, limited streaming experience, quality gates required at Silver,
15-min freshness SLA.

## Options considered
a) DLT: streaming tables + materialized views + expectations
b) Hand-rolled Structured Streaming jobs with custom quality checks
c) Scheduled batch jobs (no streaming)

## Decision
(a)

## Why
<YOUR reasoning — Day 24. Anchor it in the client brief: who operates this
after handover? Where do quality gates live? Who owns checkpoints/retries?>

## Trade-offs accepted
<fill: less custom state control; framework lock-in; debugging is
platform-mediated>

## Revisit when
<fill: custom stateful logic or sub-minute latency required>
