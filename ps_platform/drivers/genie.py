"""Genie: natural-language data Q&A via the Conversation API.

This is the conversational layer of the platform. Genie turns a plain-English
question into governed SQL over a Genie space and returns the answer. Unity
Catalog permissions are inherited at query time, so masks/grants still apply.

Requires GENIE_SPACE_ID in .env (the id in a Genie space URL:
    https://<host>/genie/rooms/<SPACE_ID>).
"""
from __future__ import annotations

import json
import os

from .connection import get_client, load_env
from .sql import default_warehouse_id


def ensure_space(
    title: str,
    tables: list[str],
    *,
    description: str | None = None,
    warehouse_id: str | None = None,
    space_id: str | None = None,
) -> str:
    """Create (or update) a Genie space scoped to `tables`; return its space_id.

    The serialized_space schema (reverse-engineered from the API) is:
        {"version": 2, "data_sources": {"tables": [{"identifier": "cat.sch.tbl"}]}}

    If `space_id` is given the space is updated in place (idempotent re-runs),
    otherwise a new space is created. This is what lets an engagement provision
    its own conversational layer without any manual UI clicks.
    """
    load_env()
    w = get_client()
    wid = warehouse_id or default_warehouse_id()
    serialized = json.dumps({
        "version": 2,
        "data_sources": {"tables": [{"identifier": t} for t in tables]},
    })

    if space_id:
        space = w.genie.update_space(
            space_id,
            title=title,
            description=description,
            warehouse_id=wid,
            serialized_space=serialized,
        )
    else:
        space = w.genie.create_space(
            warehouse_id=wid,
            serialized_space=serialized,
            title=title,
            description=description,
        )
    return space.space_id


def _rows_to_text(stmt, limit: int = 20) -> str:
    try:
        cols = [c.name for c in stmt.manifest.schema.columns]
        data = stmt.result.data_array or []
    except Exception:  # noqa: BLE001
        return ""
    if not cols:
        return ""
    lines = [" | ".join(cols)]
    for row in data[:limit]:
        lines.append(" | ".join("" if v is None else str(v) for v in row))
    return "\n".join(lines)


def ask(question: str, space_id: str | None = None) -> str:
    """Ask Genie a question; returns its text answer, generated SQL, and rows."""
    load_env()
    sid = space_id or os.environ.get("GENIE_SPACE_ID")
    if not sid:
        return ("Genie is not configured. Set GENIE_SPACE_ID in .env "
                "(the id in a Genie space URL: /genie/rooms/<SPACE_ID>).")

    w = get_client()
    msg = w.genie.start_conversation_and_wait(sid, question)

    parts: list[str] = []
    for att in (msg.attachments or []):
        text = getattr(att, "text", None)
        if text and getattr(text, "content", None):
            parts.append(text.content)

        query = getattr(att, "query", None)
        if query:
            if getattr(query, "description", None):
                parts.append(query.description)
            if getattr(query, "query", None):
                parts.append(f"Generated SQL:\n{query.query}")
            try:
                res = w.genie.get_message_attachment_query_result(
                    sid, msg.conversation_id, msg.id, att.attachment_id
                )
                table = _rows_to_text(res.statement_response)
                if table:
                    parts.append(f"Result:\n{table}")
            except Exception as e:  # noqa: BLE001
                parts.append(f"(could not fetch query result: {e})")

    return "\n\n".join(parts) if parts else "(Genie returned no answer)"
