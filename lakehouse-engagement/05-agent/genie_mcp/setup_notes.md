# Genie / MCP Setup Notes (Day 33)

## Path A — Genie (if available on your tier)
1. Create a Genie space scoped to `northwind_*.gold` only.
2. Seed it with 5 example questions ("revenue by store last week",
   "top 10 customers by spend") and verify answers against SQL you trust.
3. Expose via MCP per current Databricks MCP docs (they move fast — check
   docs the day you build, not from memory).

## Path B — SQL-warehouse MCP fallback
1. Small serverless SQL warehouse.
2. MCP server exposing ONE tool: `query_gold(sql)` — read-only, statement
   allow-list (SELECT only), schema-qualified to gold.
3. The demo is identical from the audience's seat.

## Demo question script (pick 2 for the 45-second demo slot)
- "Which store had the highest revenue yesterday?"
- "Show unique customers per store for the last 7 days."
- One that touches the masked table — showing the mask holding through the
  agent is the governance mic-drop.
