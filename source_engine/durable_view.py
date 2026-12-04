from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from typing import Any

SEAL_SCHEMA = "popular_rules_source_durable_bridge_v3"
SHA40 = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
IDENTITY_FIELDS = (
    "content_digest",
    "evidence_digest",
    "policy_digest",
    "generator_digest",
    "release_digest",
    "release_identity_version",
)


def _read_json(path: Path, label: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"{label} cannot be read: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"{label} must be a JSON object: {path}")
    return value


def _safe_relative_path(root: Path, value: str, label: str) -> Path:
    relative = PurePosixPath(value)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise RuntimeError(f"{label} is not a safe repository-relative path: {value!r}")
    resolved_root = root.resolve()
    resolved = root.joinpath(*relative.parts).resolve()
    if not resolved.is_relative_to(resolved_root):
        raise RuntimeError(f"{label} escapes the repository root: {value!r}")
    return resolved


def load_durable_snapshot_manifest(
    service_id: str, root: Path = Path(".")
) -> dict[str, Any] | None:
    """Return the manifest identity pinned by the latest complete Durable Bridge seal.

    A newer candidate-only snapshot may exist without a Durable Release. It
    must not become the Lifecycle or Phase-2 identity until Durable Bridge
    explicitly persists that exact snapshot and release.
    """
    report_path = root / "reports" / "durable-bridge" / "latest.json"
    if not report_path.is_file():
        return None

    report = _read_json(report_path, "Durable Bridge seal")
    if report.get("schema") != SEAL_SCHEMA:
        raise RuntimeError("unsupported Durable Bridge seal schema")
    for field in ("run_completeness", "batch_completeness", "seal_completeness"):
        if report.get(field) != "COMPLETE":
            raise RuntimeError(f"Durable Bridge seal is incomplete: {field}={report.get(field)!r}")

    persistence_commit = str(report.get("persistence_commit") or "")
    if not SHA40.fullmatch(persistence_commit):
        raise RuntimeError("Durable Bridge persistence_commit is invalid")

    services = report.get("services")
    try:
        persisted_count = int(report.get("persisted_count", -1))
    except (TypeError, ValueError) as exc:
        raise RuntimeError("Durable Bridge persisted_count is invalid") from exc
    if not isinstance(services, dict) or persisted_count != len(services):
        raise RuntimeError("Durable Bridge service closure is incomplete")
    if report.get("incomplete") or report.get("missing_from_execution"):
        raise RuntimeError("Durable Bridge seal reports incomplete service execution")

    item = services.get(str(service_id))
    if item is None:
        return None
    if not isinstance(item, dict) or item.get("status") != "PERSISTED":
        return None
    if str(item.get("source_ref") or "") != persistence_commit:
        raise RuntimeError(f"{service_id}: service source_ref differs from Durable Bridge persistence_commit")

    snapshot_id = str(item.get("snapshot_id") or "")
    if not snapshot_id or PurePosixPath(snapshot_id).name != snapshot_id or snapshot_id in {".", ".."}:
        raise RuntimeError(f"{service_id}: invalid snapshot_id in Durable Bridge seal")

    release_path_value = str(item.get("release_path") or "")
    expected_release_path = f"releases/{service_id}/{snapshot_id}/release.json"
    if release_path_value != expected_release_path:
        raise RuntimeError(f"{service_id}: release_path does not match sealed snapshot identity")

    manifest_path = _safe_relative_path(
        root, f"snapshots/{snapshot_id}/manifest.json", f"{service_id} snapshot manifest"
    )
    release_path = _safe_relative_path(root, release_path_value, f"{service_id} release")
    manifest = _read_json(manifest_path, f"{service_id} sealed snapshot manifest")
    release = _read_json(release_path, f"{service_id} sealed release")

    for field, expected in (("service_id", str(service_id)), ("snapshot_id", snapshot_id)):
        if str(manifest.get(field) or "") != expected:
            raise RuntimeError(f"{service_id}: snapshot manifest {field} mismatch")
        if str(release.get(field) or "") != expected:
            raise RuntimeError(f"{service_id}: release {field} mismatch")

    for field in IDENTITY_FIELDS:
        expected = str(item.get(field) or "")
        if not expected:
            raise RuntimeError(f"{service_id}: Durable Bridge seal lacks {field}")
        if str(manifest.get(field) or "") != expected:
            raise RuntimeError(f"{service_id}: snapshot manifest {field} differs from Durable Bridge seal")
        if str(release.get(field) or "") != expected:
            raise RuntimeError(f"{service_id}: release {field} differs from Durable Bridge seal")

    checksums = release.get("checksums")
    if not isinstance(checksums, dict) or not checksums:
        raise RuntimeError(f"{service_id}: sealed release checksums are missing")
    expected_domains_sha = str(item.get("expected_sha256") or "")
    if not SHA256.fullmatch(expected_domains_sha) or checksums.get("domains.txt") != expected_domains_sha:
        raise RuntimeError(f"{service_id}: sealed domains checksum is invalid")

    snapshot_root = _safe_relative_path(root, f"snapshots/{snapshot_id}", f"{service_id} snapshot")
    for filename, expected_sha in sorted(checksums.items()):
        if PurePosixPath(filename).name != filename or filename in {"", ".", ".."}:
            raise RuntimeError(f"{service_id}: unsafe snapshot checksum path {filename!r}")
        if not isinstance(expected_sha, str) or not SHA256.fullmatch(expected_sha):
            raise RuntimeError(f"{service_id}: malformed snapshot checksum for {filename!r}")
        path = snapshot_root / filename
        if not path.is_file():
            raise RuntimeError(f"{service_id}: sealed snapshot file is missing: {filename}")
        actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            raise RuntimeError(f"{service_id}: sealed snapshot checksum mismatch: {filename}")

    validation = release.get("validation") or {}
    if manifest.get("release_state") != validation.get("release_state"):
        raise RuntimeError(f"{service_id}: snapshot and release state disagree")

    return manifest
