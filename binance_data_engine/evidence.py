"""Immutable, hash-verifiable persistence for public Binance evidence snapshots."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class EvidenceBundle:
    directory: Path
    snapshot_path: Path
    manifest_path: Path
    sha256: str
    size_bytes: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "directory": str(self.directory),
            "snapshot_path": str(self.snapshot_path),
            "manifest_path": str(self.manifest_path),
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
        }


def _json_bytes(value: Any) -> bytes:
    try:
        text = json.dumps(
            value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Evidence payload is not valid finite JSON: {exc}") from exc
    return (text + "\n").encode("utf-8")


def write_json_atomic(value: Any, output_path: str | Path) -> Path:
    """Write a JSON file through a same-directory temporary file and atomic replace."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    content = _json_bytes(value)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{destination.name}.", suffix=".tmp",
            dir=destination.parent, delete=False
        ) as stream:
            temporary_path = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_path, destination)
        temporary_path = None
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
    return destination


def _write_new_file(path: Path, content: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def _response_summary(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    keys = (
        "status", "error", "reason", "normalization_status",
        "normalization_error", "response_metadata",
    )
    return {key: value[key] for key in keys if key in value}


def _retrieval_provenance(snapshot: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    symbols = snapshot.get("symbols", {})
    if not isinstance(symbols, dict):
        return result
    for symbol, item in symbols.items():
        if not isinstance(item, dict):
            continue
        entry: dict[str, Any] = {}
        for key in ("pagination", "response_metadata"):
            if key in item:
                entry[key] = item[key]
        history = item.get("indicator_history")
        if isinstance(history, dict):
            entry["indicator_history"] = {
                key: history[key]
                for key in (
                    "candle_count", "expected_candle_count",
                    "pagination", "response_metadata",
                )
                if key in history
            }
        ticker = _response_summary(item.get("ticker_24h"))
        if ticker is not None:
            entry["ticker_24h"] = ticker
        derivatives = item.get("derivatives")
        if isinstance(derivatives, dict):
            endpoint_summaries = {
                name: summary
                for name, value in derivatives.items()
                if (summary := _response_summary(value)) is not None
            }
            if endpoint_summaries:
                entry["derivatives"] = endpoint_summaries
        result[str(symbol)] = entry
    return result


def persist_evidence_bundle(
    snapshot: dict[str, Any],
    evidence_root: str | Path,
    artifact_prefix: str = "binance-snapshot",
) -> EvidenceBundle:
    """Persist an immutable snapshot plus a SHA-256 provenance manifest.

    Publication uses a temporary directory on the target filesystem and one
    directory rename. Existing bundles are never overwritten.
    """
    if not isinstance(snapshot, dict):
        raise TypeError("snapshot must be a dictionary")
    if snapshot.get("read_only") is not True:
        raise ValueError("Only explicitly read-only market-data snapshots can be persisted")
    symbols = snapshot.get("symbols")
    if not isinstance(symbols, dict) or not symbols:
        raise ValueError("snapshot must contain a non-empty symbols object")

    snapshot_content = _json_bytes(snapshot)
    digest = hashlib.sha256(snapshot_content).hexdigest()
    persisted_at = datetime.now(timezone.utc)
    timestamp = persisted_at.strftime("%Y%m%dT%H%M%S%fZ")
    safe_prefix = re.sub(r"[^A-Za-z0-9._-]+", "-", str(artifact_prefix)).strip("-._")
    if not safe_prefix:
        safe_prefix = "binance-evidence"
    bundle_name = f"{safe_prefix}-{timestamp}-{digest[:12]}-{uuid.uuid4().hex[:8]}"

    root = Path(evidence_root)
    root.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{bundle_name}.tmp-", dir=root))
    final_directory = root / bundle_name

    window_keys = (
        "report_date", "window_start_utc", "cutoff_utc", "data_cutoff_utc",
        "session_start_utc", "session_end_utc",
    )
    manifest = {
        "manifest_schema_version": "1.0",
        "persisted_at_utc": persisted_at.isoformat().replace("+00:00", "Z"),
        "generated_at_utc": snapshot.get("generated_at_utc"),
        "binance_server_time_utc": snapshot.get("binance_server_time_utc"),
        "source": snapshot.get("source", "Not supplied"),
        "read_only": True,
        "market": snapshot.get("market"),
        "interval": snapshot.get("interval"),
        "data_status": snapshot.get("data_status"),
        "window": {key: snapshot[key] for key in window_keys if key in snapshot},
        "symbols": list(symbols.keys()),
        "provenance": snapshot.get("provenance", []),
        "retrieval_provenance": _retrieval_provenance(snapshot),
        "artifact": {
            "filename": "snapshot.json",
            "media_type": "application/json",
            "serialization": "UTF-8 JSON, sorted keys, two-space indentation, trailing newline",
            "sha256": digest,
            "size_bytes": len(snapshot_content),
        },
    }
    try:
        _write_new_file(staging / "snapshot.json", snapshot_content)
        _write_new_file(staging / "manifest.json", _json_bytes(manifest))
        os.replace(staging, final_directory)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    verification = verify_evidence_bundle(final_directory)
    if not verification["valid"]:
        raise OSError("Evidence bundle failed its post-publication integrity check")
    return EvidenceBundle(
        directory=final_directory,
        snapshot_path=final_directory / "snapshot.json",
        manifest_path=final_directory / "manifest.json",
        sha256=digest,
        size_bytes=len(snapshot_content),
    )


def verify_evidence_bundle(bundle_directory: str | Path) -> dict[str, Any]:
    """Verify the snapshot bytes against the bundle's manifest."""
    directory = Path(bundle_directory)
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("manifest_schema_version") != "1.0":
        raise ValueError("Unsupported evidence manifest schema version")
    artifact = manifest.get("artifact")
    if not isinstance(artifact, dict):
        raise ValueError("Evidence manifest is missing its artifact descriptor")
    filename = artifact.get("filename")
    if not isinstance(filename, str) or Path(filename).name != filename:
        raise ValueError("Evidence artifact filename must be a simple relative filename")
    expected_hash = artifact.get("sha256")
    if not isinstance(expected_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
        raise ValueError("Evidence manifest contains an invalid SHA-256 digest")
    artifact_path = directory / filename
    content = artifact_path.read_bytes()
    actual_hash = hashlib.sha256(content).hexdigest()
    expected_size = artifact.get("size_bytes")
    actual_size = len(content)
    hash_matches = actual_hash == expected_hash
    size_matches = actual_size == expected_size
    return {
        "valid": hash_matches and size_matches,
        "manifest_path": str(manifest_path),
        "artifact_path": str(artifact_path),
        "expected_sha256": expected_hash,
        "actual_sha256": actual_hash,
        "expected_size_bytes": expected_size,
        "actual_size_bytes": actual_size,
        "checks": {"sha256": hash_matches, "size_bytes": size_matches},
    }
