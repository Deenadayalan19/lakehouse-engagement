"""Workspace connection: resolve a WorkspaceClient for the active profile.

Multi-client aware. The *active profile* is an ambient setting (a contextvar) so
driver code keeps calling ``get_client()`` with no arguments — the CLI activates
the right client workspace once, per engagement, and every driver call underneath
targets it. With no profile activated, the .env credentials are used (the
original single-workspace behaviour), so nothing breaks.
"""
from __future__ import annotations

import contextlib
import os
from contextvars import ContextVar
from pathlib import Path

from dotenv import load_dotenv
from databricks.sdk import WorkspaceClient

from . import profiles

# repo root = three levels up from ps_platform/drivers/connection.py
REPO_ROOT = Path(__file__).resolve().parents[2]
ENV_PATH = REPO_ROOT / ".env"

# Ambient "which client workspace are we talking to right now".
_active_profile: ContextVar[str | None] = ContextVar("active_profile", default=None)

# One cached WorkspaceClient per resolved profile name.
_clients: dict[str, WorkspaceClient] = {}


def load_env() -> None:
    """Load DATABRICKS_* vars from the repo-root .env (idempotent)."""
    load_dotenv(ENV_PATH)


@contextlib.contextmanager
def using_profile(profile: str | None):
    """Activate a connection profile for the duration of the block."""
    token = _active_profile.set(profile)
    try:
        yield
    finally:
        _active_profile.reset(token)


def active_profile() -> str | None:
    return _active_profile.get()


def set_active_profile(profile: str | None) -> None:
    """Set the active profile for the rest of the process (CLI one-shot use)."""
    _active_profile.set(profile)


def get_client(profile: str | None = None) -> WorkspaceClient:
    """Return a cached WorkspaceClient for the given (or active) profile."""
    load_env()
    name = profile if profile is not None else _active_profile.get()
    resolved = profiles.resolve(name)
    if resolved.name not in _clients:
        _clients[resolved.name] = WorkspaceClient(**resolved.kwargs)
    return _clients[resolved.name]


def current_user_name(profile: str | None = None) -> str:
    return get_client(profile).current_user.me().user_name


def workspace_host(profile: str | None = None) -> str:
    """Host of the active/given workspace (from the resolved profile)."""
    load_env()
    name = profile if profile is not None else _active_profile.get()
    try:
        host = profiles.resolve(name).kwargs.get("host")
    except profiles.ProfileError:
        host = None
    return host or os.environ.get("DATABRICKS_HOST", "")
