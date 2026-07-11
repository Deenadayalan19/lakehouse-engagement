"""The engagement engine: model, plan, state, executor, verify, report.

Lifecycle:  spec (engagement.yaml)  ->  PLAN  ->  APPLY  ->  VERIFY  ->  REPORT
Every phase is idempotent and audited; nothing mutates a workspace without a
Plan the consultant has seen first (dry-run is the default).
"""
