"""AI Insight Engine — the platform reads the client's data and reasons about it.

After the Gold layer is built, this module profiles it with analytical SQL and
then asks a Databricks-served foundation model (via the in-warehouse `ai_query`
function) to write an executive-grade narrative: headline, key findings, and
recommendations grounded strictly in the computed numbers. No external API keys —
the intelligence runs inside the client's own Databricks workspace.
"""
