"""Unity Catalog governance baseline: PII column-masking + role grants.

Encodes the PS-standard "PII is provably hidden from analysts" control:
a governed dimension table, a column-mask function that redacts the sensitive
column for a named group, the mask binding, and a read grant. Governance is
enforced by Unity Catalog at query time — not by application code.

Config (engagement.yaml -> config.governance):
    table:  dimension table name (default 'customers')
    column: PII column to mask     (default 'email')
    group:  group that sees masked (default 'analysts')
"""
from __future__ import annotations

from ..engagement.model import Engagement, Resource, SuccessCriterion
from .base import Blueprint, register


class UcGovernance(Blueprint):
    name = "uc_governance"

    def _cfg(self, e: Engagement) -> dict:
        cfg = dict(e.config.get("governance", {}))
        cfg.setdefault("table", "customers")
        cfg.setdefault("column", "email")
        cfg.setdefault("group", "analysts")
        # create_table=False lets governance mask an EXISTING table (e.g. one
        # built by poc_synthetic) instead of creating its own sample table.
        cfg.setdefault("create_table", True)
        return cfg

    def resources(self, e: Engagement) -> list[Resource]:
        c = self._cfg(e)
        fq = f"{e.catalog}.{e.schema}"
        table, col, group = c["table"], c["column"], c["group"]
        mask_fn = f"{fq}.mask_{col}"

        create_table = (
            f"CREATE OR REPLACE TABLE {fq}.{table} AS "
            f"SELECT * FROM VALUES "
            f"(1,'Ann Analyst','ann@northwind.com'),"
            f"(2,'Bob Buyer','bob@northwind.com') "
            f"AS t(customer_id, name, {col})"
        )
        create_fn = (
            f"CREATE OR REPLACE FUNCTION {mask_fn}({col} STRING) RETURNS STRING "
            f"RETURN CASE WHEN is_account_group_member('{group}') "
            f"THEN '***REDACTED***' ELSE {col} END"
        )
        bind_mask = (
            f"ALTER TABLE {fq}.{table} ALTER COLUMN {col} SET MASK {mask_fn}"
        )
        grant = f"GRANT SELECT ON SCHEMA {fq} TO `account users`"

        resources: list[Resource] = []
        if c["create_table"]:
            resources.append(
                Resource("run_sql", f"table:{fq}.{table}",
                         {"statement": create_table},
                         f"Governed dimension carrying PII ({col})"))
        resources += [
            Resource("run_sql", f"function:{mask_fn}",
                     {"statement": create_fn},
                     f"Column-mask function redacting {col} for group '{group}'"),
            Resource("run_sql", f"mask:{fq}.{table}.{col}",
                     {"statement": bind_mask},
                     f"Bind the mask so '{group}' never sees raw {col}"),
            Resource("run_sql", f"grant:{fq}",
                     {"statement": grant},
                     "Grant analysts masked read access to the schema"),
        ]
        return resources

    def success_criteria(self, e: Engagement) -> list[SuccessCriterion]:
        c = self._cfg(e)
        return [
            SuccessCriterion(
                id="mask_fn_exists",
                description=f"Column-mask function for {c['column']} is registered",
                expectation="mask function present in Unity Catalog",
                check_sql=(
                    f"SELECT count(*) AS fn FROM {e.catalog}.information_schema.routines "
                    f"WHERE routine_schema='{e.schema}' "
                    f"AND routine_name='mask_{c['column']}'"
                ),
            ),
        ]


register(UcGovernance())
