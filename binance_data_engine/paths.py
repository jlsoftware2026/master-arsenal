"""Resolve per-user persistent paths for packaged Windows use."""
from __future__ import annotations

import os
from pathlib import Path


def _persistent_workspace_root(environ: dict[str, str], platform: str) -> Path:
    if platform == "nt":
        local_app_data = environ.get("LOCALAPPDATA")
        return (
            Path(local_app_data) if local_app_data
            else Path.home() / "AppData" / "Local"
        ) / "MASTER-ARSENAL" / "workspace" / "data"
    return Path(".")


def default_snapshot_output(environ: dict[str, str] | None = None, *, platform: str | None = None) -> Path:
    """Keep default snapshots outside the replaceable application installation."""
    env = os.environ if environ is None else environ
    current_platform = os.name if platform is None else platform
    if current_platform == "nt":
        return _persistent_workspace_root(env, current_platform) / "snapshots" / "snapshot.json"
    return Path("snapshot.json")


def default_evidence_directory(environ: dict[str, str] | None = None, *, platform: str | None = None) -> Path:
    """Return the durable evidence-bundle directory for the current user."""
    env = os.environ if environ is None else environ
    current_platform = os.name if platform is None else platform
    if current_platform == "nt":
        return _persistent_workspace_root(env, current_platform) / "evidence"
    return Path("evidence")
