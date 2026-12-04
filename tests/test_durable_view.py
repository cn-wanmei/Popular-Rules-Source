from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from source_engine.durable_view import load_durable_snapshot_manifest


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True) + "\n", encoding="utf-8")


def _sealed_fixture(root: Path) -> dict:
    service = "example"
    snapshot_id = "snap-example-durable"
    domains = b"example.com\n"
    domains_sha = hashlib.sha256(domains).hexdigest()
    identity = {
        "content_digest": "1" * 64,
        "evidence_digest": "2" * 64,
        "policy_digest": "3" * 64,
        "generator_digest": "4" * 64,
        "release_digest": "5" * 64,
        "release_identity_version": "2",
    }
    manifest = {
        "service_id": service,
        "snapshot_id": snapshot_id,
        **identity,
        "release_state": "CANDIDATE",
        "created_at": "2026-12-01T00:00:00Z",
    }
    snapshot_root = root / "snapshots" / snapshot_id
    snapshot_root.mkdir(parents=True, exist_ok=True)
    (snapshot_root / "domains.txt").write_bytes(domains)
    _write_json(snapshot_root / "manifest.json", manifest)
    manifest_sha = hashlib.sha256((snapshot_root / "manifest.json").read_bytes()).hexdigest()
    release = {
        "service_id": service,
        "snapshot_id": snapshot_id,
        **identity,
        "checksums": {"domains.txt": domains_sha, "manifest.json": manifest_sha},
        "validation": {"release_state": "CANDIDATE"},
    }
    _write_json(root / "releases" / service / snapshot_id / "release.json", release)
    item = {
        "status": "PERSISTED",
        "source_ref": "a" * 40,
        "snapshot_id": snapshot_id,
        "release_path": f"releases/{service}/{snapshot_id}/release.json",
        "expected_sha256": domains_sha,
        **identity,
    }
    report = {
        "schema": "popular_rules_source_durable_bridge_v3",
        "run_completeness": "COMPLETE",
        "batch_completeness": "COMPLETE",
        "seal_completeness": "COMPLETE",
        "persisted_count": 1,
        "persistence_commit": "a" * 40,
        "incomplete": [],
        "missing_from_execution": [],
        "services": {service: item},
    }
    _write_json(root / "reports" / "durable-bridge" / "latest.json", report)
    return manifest


def test_durable_view_ignores_newer_candidate_only_snapshot(tmp_path: Path) -> None:
    expected = _sealed_fixture(tmp_path)
    candidate_id = "snap-example-new-candidate"
    candidate = {
        **expected,
        "snapshot_id": candidate_id,
        "release_digest": "9" * 64,
        "created_at": "2026-12-04T00:00:00Z",
    }
    _write_json(tmp_path / "snapshots" / candidate_id / "manifest.json", candidate)

    actual = load_durable_snapshot_manifest("example", tmp_path)

    assert actual is not None
    assert actual["snapshot_id"] == "snap-example-durable"
    assert actual["release_digest"] == "5" * 64


def test_durable_view_fails_closed_when_seal_is_incomplete(tmp_path: Path) -> None:
    _sealed_fixture(tmp_path)
    path = tmp_path / "reports" / "durable-bridge" / "latest.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    report["seal_completeness"] = "INCOMPLETE"
    _write_json(path, report)

    with pytest.raises(RuntimeError, match="seal_completeness"):
        load_durable_snapshot_manifest("example", tmp_path)


def test_durable_view_fails_closed_when_release_identity_drifts(tmp_path: Path) -> None:
    _sealed_fixture(tmp_path)
    path = tmp_path / "releases" / "example" / "snap-example-durable" / "release.json"
    release = json.loads(path.read_text(encoding="utf-8"))
    release["release_digest"] = "9" * 64
    _write_json(path, release)

    with pytest.raises(RuntimeError, match="release_digest"):
        load_durable_snapshot_manifest("example", tmp_path)


def test_durable_view_returns_none_for_unpersisted_service(tmp_path: Path) -> None:
    _sealed_fixture(tmp_path)

    assert load_durable_snapshot_manifest("not-persisted", tmp_path) is None


def test_durable_view_returns_none_without_a_seal(tmp_path: Path) -> None:
    assert load_durable_snapshot_manifest("example", tmp_path) is None


def test_durable_view_fails_closed_when_service_source_ref_drifts(tmp_path: Path) -> None:
    _sealed_fixture(tmp_path)
    path = tmp_path / "reports" / "durable-bridge" / "latest.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    report["services"]["example"]["source_ref"] = "b" * 40
    _write_json(path, report)

    with pytest.raises(RuntimeError, match="source_ref differs from Durable Bridge persistence_commit"):
        load_durable_snapshot_manifest("example", tmp_path)
