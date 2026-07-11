"""Execute a deployed notebook via a one-time job run (serverless compute)."""
from __future__ import annotations

from dataclasses import dataclass

from databricks.sdk.service.jobs import SubmitTask, NotebookTask

from .connection import get_client


@dataclass
class RunResult:
    run_id: int
    state: str
    result_state: str | None
    url: str


def run_notebook(notebook_path: str, run_name: str = "ps_platform_run") -> RunResult:
    """Submit a one-time serverless run of a notebook and wait for completion."""
    w = get_client()
    run = w.jobs.submit(
        run_name=run_name,
        tasks=[SubmitTask(task_key="notebook",
                          notebook_task=NotebookTask(notebook_path=notebook_path))],
    ).result()
    st = run.state
    return RunResult(
        run_id=run.run_id,
        state=str(st.life_cycle_state) if st else "UNKNOWN",
        result_state=str(st.result_state) if st and st.result_state else None,
        url=run.run_page_url or "",
    )
