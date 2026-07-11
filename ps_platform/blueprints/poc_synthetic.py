"""POC synthetic-data accelerator: stand up realistic, client-flavored data fast.

For a proof-of-concept you rarely have the client's real data on day one. This
blueprint generates a believable dataset in the client's domain (orders with
regions, categories, amounts and a customer email) as a Bronze fact table, then
rolls it up to a Gold daily aggregate — the surface a dashboard and Genie sit on.
The email column is deliberately PII so it pairs with the uc_governance blueprint
to demo masking.

Config (engagement.yaml -> config.poc):
    rows:        raw orders to synthesize     (default 5000)
    days:        history window in days        (default 30)
    regions:     dimension values              (default 4 regions)
    categories:  dimension values              (default 4 categories)
    email_domain:for the synthetic PII column  (default 'client.example.com')
"""
from __future__ import annotations

from ..engagement.model import Engagement, Resource, SuccessCriterion
from .base import Blueprint, register


def _sql_array(values: list[str]) -> str:
    inner = ", ".join(f"'{v}'" for v in values)
    return f"array({inner})"


class PocSynthetic(Blueprint):
    name = "poc_synthetic"

    def _cfg(self, e: Engagement) -> dict:
        c = dict(e.config.get("poc", {}))
        c.setdefault("rows", 5000)
        c.setdefault("days", 30)
        c.setdefault("regions", ["North", "South", "East", "West"])
        c.setdefault("categories", ["Apparel", "Home", "Electronics", "Grocery"])
        c.setdefault("email_domain", "client.example.com")
        return c

    def resources(self, e: Engagement) -> list[Resource]:
        c = self._cfg(e)
        fq = f"{e.catalog}.{e.schema}"
        bronze, gold = f"{fq}.bronze_orders", f"{fq}.gold_daily_revenue"
        regions = _sql_array(c["regions"])
        cats = _sql_array(c["categories"])
        nreg, ncat = len(c["regions"]), len(c["categories"])
        rows, days, domain = c["rows"], c["days"], c["email_domain"]

        # rand() (seedless) varies per row for spread; hash(id, salt) is a stable
        # per-row pick for dimensions and the customer number, so customer_id and
        # email stay consistent for the same synthetic customer.
        gen_bronze = (
            f"CREATE OR REPLACE TABLE {bronze} AS SELECT "
            f"uuid() AS order_id, "
            # whole-day offsets (0..days-1) so every day is a full day — avoids a
            # partial-day low outlier at the series edge.
            f"date_add(current_date(), -CAST(rand()*{days} AS INT)) AS order_ts, "
            f"element_at({regions}, pmod(hash(id, 1), {nreg}) + 1) AS region, "
            f"element_at({cats}, pmod(hash(id, 2), {ncat}) + 1) AS category, "
            f"ROUND(10 + rand()*490, 2) AS amount, "
            f"concat('cust_', pmod(hash(id), 200) + 1) AS customer_id, "
            f"concat('cust', pmod(hash(id), 200) + 1, '@{domain}') AS email "
            f"FROM range({rows}) AS t(id)"
        )
        gen_gold = (
            f"CREATE OR REPLACE TABLE {gold} AS SELECT "
            f"to_date(order_ts) AS day, region, category, "
            f"ROUND(SUM(amount), 2) AS revenue, COUNT(*) AS orders "
            f"FROM {bronze} GROUP BY 1, 2, 3"
        )

        return [
            Resource("create_schema", f"schema:{fq}",
                     {"catalog": e.catalog, "schema": e.schema},
                     "Isolated schema for the client's POC data"),
            Resource("run_sql", f"table:{bronze}",
                     {"statement": gen_bronze},
                     f"Synthetic Bronze fact ({rows} orders over {days} days) incl. PII email"),
            Resource("run_sql", f"table:{gold}",
                     {"statement": gen_gold},
                     "Gold daily revenue aggregate (dashboard + Genie surface)"),
        ]

    def success_criteria(self, e: Engagement) -> list[SuccessCriterion]:
        return [
            SuccessCriterion(
                id="poc_gold_populated",
                description="POC Gold daily-revenue table has data",
                expectation="at least one day of synthetic revenue",
                check_sql=f"SELECT count(*) AS rows "
                          f"FROM {e.catalog}.{e.schema}.gold_daily_revenue",
            ),
        ]


register(PocSynthetic())
