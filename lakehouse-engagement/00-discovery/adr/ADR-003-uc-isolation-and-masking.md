# ADR-003: Unity Catalog layout, PII strategy, and ownership model

Status: accepted
Date: <fill on Day 25>

## Context
PII must be provably hidden from analysts. Finance wants per-team cost
attribution. Platform team fears losing control to "another managed service."

## Options considered (PII)
a) Column masks on the Silver/Gold customer tables
b) A separate restricted catalog with cleansed copies for analysts
c) Filtered views per role

## Options considered (layout)
a) catalogs per environment (dev/prod), schemas per layer (bronze/silver/gold)
b) catalog per layer
c) single catalog, schema sprawl

## Decision
<fill — Day 25. Also decide: managed vs external tables, and why a service
principal owns production.>

## Why
<YOUR reasoning. The security team's objection is answered by: storage
credentials wrap the client's own cloud IAM — write that argument in your
own words.>

## Trade-offs accepted
<fill>

## Revisit when
<fill: e.g. a second business unit onboards → workspace-catalog binding>
