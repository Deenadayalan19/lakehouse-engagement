# ADR-005: Governed natural-language access — Genie/MCP pattern

Status: accepted
Date: <fill on Day 33>

## Context
Analytics team wants self-serve answers "without tickets." Any AI access
must inherit UC governance — the agent must never see what the user can't.

## Options considered
a) Genie space over Gold, exposed via MCP
b) MCP tool calling the SQL warehouse directly with the caller's identity
c) A custom RAG app over exported extracts (rejected: creates an ungoverned copy)

## Decision
<fill on Day 33 — (a) if Genie is available on your tier, else (b);
document the substitution honestly.>

## Why
<YOUR reasoning: why governance must sit UNDER the agent, not inside its prompt.>

## Trade-offs accepted
<fill>

## Revisit when
<fill>
