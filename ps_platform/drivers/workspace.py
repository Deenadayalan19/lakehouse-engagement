"""Workspace object operations: upload notebooks."""
from __future__ import annotations

import io

from databricks.sdk.service.workspace import ImportFormat, Language

from .connection import get_client


def upload_notebook(
    path: str,
    source: str,
    language: Language = Language.PYTHON,
    overwrite: bool = True,
) -> str:
    """Upload a notebook to the workspace, creating parent dirs as needed."""
    w = get_client()
    parent = path.rsplit("/", 1)[0]
    if parent:
        w.workspace.mkdirs(parent)
    w.workspace.upload(
        path,
        io.BytesIO(source.encode("utf-8")),
        format=ImportFormat.SOURCE,
        language=language,
        overwrite=overwrite,
    )
    return path


def delete_notebook(path: str) -> None:
    """Delete a notebook (used by teardown/rollback). No-op if already gone."""
    try:
        get_client().workspace.delete(path)
    except Exception as ex:  # noqa: BLE001
        if "not exist" not in str(ex).lower() and "not found" not in str(ex).lower():
            raise
