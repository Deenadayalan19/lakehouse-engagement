"""Create and run Delta Live Tables (Lakeflow Declarative) pipelines."""
from __future__ import annotations

import time
from dataclasses import dataclass

from databricks.sdk.service.pipelines import (
    PipelineLibrary,
    NotebookLibrary,
    UpdateInfoState,
)

from .connection import get_client


@dataclass
class PipelineInfo:
    pipeline_id: str
    name: str
    url: str


def create_dlt_pipeline(
    name: str,
    notebook_path: str,
    catalog: str,
    target_schema: str,
    serverless: bool = True,
    development: bool = True,
) -> PipelineInfo:
    w = get_client()
    resp = w.pipelines.create(
        name=name,
        catalog=catalog,
        target=target_schema,
        serverless=serverless,
        development=development,
        libraries=[PipelineLibrary(notebook=NotebookLibrary(path=notebook_path))],
    )
    return PipelineInfo(
        pipeline_id=resp.pipeline_id,
        name=name,
        url=f"{w.config.host}/#joblist/pipelines/{resp.pipeline_id}",
    )


def find_pipeline_id(name: str) -> str | None:
    """Return the id of the pipeline with this exact name, or None."""
    w = get_client()
    for p in w.pipelines.list_pipelines(filter=f"name LIKE '{name}'"):
        if p.name == name:
            return p.pipeline_id
    return None


def delete_pipeline(name: str) -> bool:
    """Delete a pipeline by name (used by teardown/rollback). True if deleted."""
    pid = find_pipeline_id(name)
    if not pid:
        return False
    get_client().pipelines.delete(pid)
    return True


def run_pipeline(pipeline_id: str, timeout_s: int = 600, poll_s: int = 15) -> str:
    w = get_client()
    upd = w.pipelines.start_update(pipeline_id)
    terminal = {UpdateInfoState.COMPLETED, UpdateInfoState.FAILED, UpdateInfoState.CANCELED}
    deadline = time.time() + timeout_s
    state = None
    while time.time() < deadline:
        state = w.pipelines.get_update(pipeline_id, upd.update_id).update.state
        if state in terminal:
            break
        time.sleep(poll_s)
    return str(state)
