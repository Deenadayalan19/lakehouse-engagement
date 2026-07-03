# ADR-004: Cost guardrails — policies first, alerts second

Status: accepted
Date: <fill on Day 30>

## Context
Previous project ran 3x over budget. Finance wants attribution and early warning.

## Options considered
a) Alerting only (system tables anomaly job)
b) Structural: enforced cluster policies (required tags, auto-termination,
   job clusters for scheduled work) + alerting as safety net
c) Manual monthly review

## Decision
(b)

## Why
<YOUR reasoning — Day 30. Alerts without policy changes just make the client
sad faster. Explain why job clusters over all-purpose, and why tags are the
prerequisite for any attribution at all.>

## Trade-offs accepted
<fill: policy friction for exploratory users — how do you carve out a sandbox?>

## Revisit when
<fill>
