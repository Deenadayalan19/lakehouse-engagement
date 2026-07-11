"""Connection profiles: one platform, many client workspaces.

A PS team runs engagements across many Databricks workspaces. A *profile* names
a target workspace and how to authenticate to it. Profiles live in a gitignored
``profiles.yml`` at the repo root and never contain secrets — they reference the
*names* of environment variables that hold the tokens/secrets, so credentials
stay in ``.env`` (or the shell) and out of version control.

Supported auth modes:
  - ``pat``           host + token_env               (personal access token)
  - ``oauth-m2m``     host + client_id_env + client_secret_env  (service principal)
  - ``databricks-cfg``cfg_profile                    (delegate to ~/.databrickscfg)

The special profile name ``default`` (or ``None``) falls back to the .env
credentials, preserving the original single-workspace behaviour.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
PROFILES_PATH = REPO_ROOT / "profiles.yml"
ENV_PATH = REPO_ROOT / ".env"


class ProfileError(RuntimeError):
    """Raised when a profile is missing or misconfigured."""


@dataclass
class ResolvedProfile:
    """A profile resolved to concrete WorkspaceClient kwargs (secrets included)."""
    name: str
    kwargs: dict

    @property
    def host(self) -> str:
        return self.kwargs.get("host") or f"(profile {self.name})"


def _load_profiles_file() -> dict:
    if not PROFILES_PATH.exists():
        return {}
    data = yaml.safe_load(PROFILES_PATH.read_text(encoding="utf-8")) or {}
    return data.get("profiles", {}) or {}


def list_profiles() -> list[str]:
    """Names of profiles defined in profiles.yml (excludes the .env default)."""
    return sorted(_load_profiles_file().keys())


def _require_env(var: str, profile: str) -> str:
    val = os.environ.get(var)
    if not val:
        raise ProfileError(
            f"Profile '{profile}' needs env var '{var}', which is not set. "
            f"Add it to .env or your shell (never to profiles.yml).")
    return val


def resolve(profile: str | None) -> ResolvedProfile:
    """Resolve a profile name to WorkspaceClient kwargs.

    ``None`` / ``'default'`` -> the .env DATABRICKS_HOST/DATABRICKS_TOKEN pair.
    Otherwise the profile must exist in profiles.yml.
    """
    if profile in (None, "default"):
        load_dotenv(ENV_PATH)   # self-sufficient: default creds live in .env
        host = os.environ.get("DATABRICKS_HOST")
        token = os.environ.get("DATABRICKS_TOKEN")
        if not host or not token:
            raise ProfileError(
                "No profile given and .env lacks DATABRICKS_HOST/DATABRICKS_TOKEN.")
        return ResolvedProfile("default", {"host": host, "token": token})

    profiles = _load_profiles_file()
    if profile not in profiles:
        known = ", ".join(profiles) or "(none defined)"
        raise ProfileError(
            f"Unknown profile '{profile}'. Defined in profiles.yml: {known}.")

    spec = profiles[profile] or {}
    auth = (spec.get("auth") or "pat").lower()

    if auth == "pat":
        host = spec.get("host") or _require_env("DATABRICKS_HOST", profile)
        token = _require_env(spec.get("token_env", "DATABRICKS_TOKEN"), profile)
        return ResolvedProfile(profile, {"host": host, "token": token})

    if auth == "oauth-m2m":
        host = spec.get("host") or _require_env("DATABRICKS_HOST", profile)
        client_id = _require_env(spec["client_id_env"], profile)
        client_secret = _require_env(spec["client_secret_env"], profile)
        return ResolvedProfile(profile, {
            "host": host, "client_id": client_id, "client_secret": client_secret,
        })

    if auth == "databricks-cfg":
        cfg = spec.get("cfg_profile", profile)
        return ResolvedProfile(profile, {"profile": cfg})

    raise ProfileError(f"Profile '{profile}' has unknown auth mode '{auth}'.")
