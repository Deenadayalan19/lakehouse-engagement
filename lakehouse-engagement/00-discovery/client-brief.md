# Client Brief — Northwind Retail (Fictional)

## Business context
Northwind Retail operates 200 stores across the UK. Point-of-sale (POS)
events land as JSON files in cloud storage every few seconds per store.
The ERP system (inventory, suppliers, product master) exports nightly batches.
Leadership wants store-performance dashboards that are **no more than 15
minutes stale**, and a foundation for later ML use cases (demand forecasting).

## Constraints discovered
- **Team:** 3 data engineers, strong SQL, limited streaming experience.
  Operability outweighs architectural elegance.
- **Compliance:** customer records contain PII (email, phone). Analysts must
  never see raw PII; the audit team must be able to prove that.
- **Cost:** a previous cloud project ran 3x over budget. Finance wants
  attribution by team and alerts before month-end surprises.
- **Politics:** the platform team is skeptical of "another managed service";
  the analytics team wants self-serve access "without tickets."

## Success criteria (agreed with sponsor)
1. Dashboards ≤15 min fresh, measured, not promised.
2. Zero raw-PII exposure to analyst roles, provable via audit log.
3. Pipeline operable by the existing team after a 2-week handover.
4. Cost visible per team; anomalies alerted within 24h.

## Out of scope (this phase)
- Demand-forecasting ML models (phase 2)
- Real-time (<1 min) use cases — no business case identified yet
- Migration of legacy reporting warehouse
