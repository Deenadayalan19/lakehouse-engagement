# Client use-case brief — Acme Retail

**Client:** Acme Retail (mid-market omnichannel retailer)
**Sponsor:** VP Data & Analytics
**Engagement type:** 1-week Databricks Lakehouse proof-of-concept

## Background
Acme sells apparel, home goods, electronics and groceries across four regions
(North, South, East, West). Order data currently lives in siloed systems and the
analytics team waits days for reports. Leadership wants to see whether Databricks
can give them a single, governed, self-service view of sales.

## What they want to see in the POC
1. A **daily revenue view** by region and product category they can trust.
2. **Executives should self-serve** — an at-a-glance dashboard (total revenue, a
   revenue trend, and revenue by category) without writing SQL.
3. **Ask questions in plain English** ("which region had the most revenue?") and
   get answers, so non-technical staff aren't blocked on the data team.
4. **Customer email is PII** and must be hidden from general analyst roles — they
   need to see this governance actually enforced, not promised.
5. Whatever we build must be **operable by their small (3-person) data team** and
   easy to tear down after the POC.

## Constraints
- No real customer data available for the POC — synthetic data is fine as long as
  it looks like Acme's business (orders, regions, categories, ~30 days history).
- Must run in their own Databricks workspace under Unity Catalog.

## Definition of success
- Gold daily-revenue table populated and correct.
- Published dashboard the VP can open in a browser.
- Genie space answering at least a few natural-language questions.
- Analyst role provably sees a masked email value.
