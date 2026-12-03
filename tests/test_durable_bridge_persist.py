from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from scripts.durable_bridge_persist import (
    copy_verified_artifact,
    same_identity,
    snapshots_equivalent,
)


def _identity(created_at: str = "2026-12-03T02:00:00+00:00") -> dict:
    return {
        "service_id": "example",
        "snapshot_id": "snap-example-abc",
        "content_digest": "a" * 64,
        "evidence_digest": "b" * 64,
        "policy_digest": "c" * 64,
        "generator_digest": "d" * 64,
        "release_digest": "e" * 64,
        "release_identity_version": "2",
        "generator_inputs": {
            "code_inputs": {"source_engine/build.py": "f" * 64},
            "config_inputs": {"config/source_adapters.yaml": "1" * 64},
        },
        "created_at": created_at,
    }


def _write_snapshot(root: Path, identity: dict, domains: bytes = b"example.org\n") -> None:
    root.mkdir(parents=True)
    files = {
        "domains.txt": domains,
        "snapshot_content.json": b'{"assets":[],"evidence":[]}\n',
        "manifest.json": json.dumps(identity, sort_keys=True).encode(),
        "provenance.json": json.dumps(identity, sort_keys=True).encode(),
    }
    for name, raw in files.items():
        (root / name).write_bytes(raw)
    sums = {name: hashlib.sha256(raw).hexdigest() for name, raw in files.items()}
    (root / "checksums.json").write_text(json.dumps(sums), encoding="utf-8")


def test_same_snapshot_identity_with_timestamp_only_drift_reuses_canonical_tree(tmp_path: Path) -> None:
    existing = tmp_path / "existing" / "snap-example-abc"
    incoming = tmp_path / "incoming" / "snap-example-abc"
    _write_snapshot(existing, _identity("2026-12-03T02:00:00+00:00"))
    _write_snapshot(incoming, _identity("2026-12-03T02:15:00+00:00"))
    assert snapshots_equivalent(existing, incoming)


def test_snapshot_reuse_rejects_domain_or_generator_inventory_drift(tmp_path: Path) -> None:
    existing = tmp_path / "existing" / "snap-example-abc"
    changed_domains = tmp_path / "domains" / "snap-example-abc"
    changed_inputs = tmp_path / "inputs" / "snap-example-abc"
    _write_snapshot(existing, _identity())
    _write_snapshot(changed_domains, _identity(), b"other.example.org\n")
    altered = _identity()
    altered["generator_inputs"]["code_inputs"]["source_engine/build.py"] = "9" * 64
    _write_snapshot(changed_inputs, altered)
    assert not snapshots_equivalent(existing, changed_domains)
    assert not snapshots_equivalent(existing, changed_inputs)


def test_old_immutable_artifact_without_inventory_is_not_rewritten(tmp_path: Path) -> None:
    existing = tmp_path / "existing" / "snap-example-abc"
    incoming = tmp_path / "incoming" / "snap-example-abc"
    old = _identity()
    old.pop("generator_inputs")
    _write_snapshot(existing, old)
    _write_snapshot(incoming, _identity())
    assert snapshots_equivalent(existing, incoming)


def test_copy_keeps_canonical_main_snapshot_on_same_identity(tmp_path: Path) -> None:
    existing = tmp_path / "main" / "snap-example-abc"
    incoming = tmp_path / "artifact" / "snap-example-abc"
    _write_snapshot(existing, _identity("2026-12-03T02:00:00+00:00"))
    _write_snapshot(incoming, _identity("2026-12-03T02:15:00+00:00"))
    before = (existing / "manifest.json").read_bytes()
    result = copy_verified_artifact(incoming, existing, Path("snapshots") / "snap-example-abc")
    assert result == "reused-canonical-snapshot"
    assert (existing / "manifest.json").read_bytes() == before


def test_copy_fails_closed_on_existing_snapshot_id_collision(tmp_path: Path) -> None:
    existing = tmp_path / "main" / "snap-example-abc"
    incoming = tmp_path / "artifact" / "snap-example-abc"
    _write_snapshot(existing, _identity())
    changed = _identity()
    changed["release_digest"] = "9" * 64
    _write_snapshot(incoming, changed)
    with pytest.raises(RuntimeError, match="immutable snapshot ID collision"):
        copy_verified_artifact(incoming, existing, Path("snapshots") / "snap-example-abc")


def test_immutable_identity_compares_all_digest_fields() -> None:
    left, right = _identity(), _identity()
    right["policy_digest"] = "9" * 64
    assert same_identity(left, right) is False
