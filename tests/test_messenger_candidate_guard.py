from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.messenger_candidate_guard import load_previous_domains


def _write_prior_boundary(root: Path, domains: list[str], assets: list[str] | None = None) -> None:
    directory = root / "generated" / "source" / "messenger"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "domains.txt").write_text("\n".join(domains) + "\n", encoding="utf-8")
    values = domains if assets is None else assets
    provenance = {
        "schema": "source_provenance_v3",
        "service_id": "messenger",
        "assets": [
            {"type": "domain", "value": value}
            for value in values
        ],
    }
    (directory / "provenance.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def test_load_previous_domains_reads_domains_file_and_matches_provenance_assets(tmp_path: Path):
    domains = [
        "fbmessenger.com",
        "m.me",
        "messenger.com",
        "nbabot.net",
        "www.messenger.com",
    ]
    _write_prior_boundary(tmp_path, domains)
    assert load_previous_domains(tmp_path) == domains


def test_load_previous_domains_fails_closed_when_boundary_is_empty(tmp_path: Path):
    _write_prior_boundary(tmp_path, [])
    with pytest.raises(ValueError, match="domain boundary is empty"):
        load_previous_domains(tmp_path)


def test_load_previous_domains_fails_closed_when_file_and_provenance_disagree(tmp_path: Path):
    _write_prior_boundary(
        tmp_path,
        ["messenger.com", "www.messenger.com"],
        assets=["messenger.com"],
    )
    with pytest.raises(ValueError, match="disagree"):
        load_previous_domains(tmp_path)


def test_load_previous_domains_rejects_wrong_service_identity(tmp_path: Path):
    _write_prior_boundary(tmp_path, ["messenger.com"])
    path = tmp_path / "generated" / "source" / "messenger" / "provenance.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["service_id"] = "threads"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid service identity"):
        load_previous_domains(tmp_path)


def test_load_manifest_domains_reads_domains_file_and_matches_assets(tmp_path: Path):
    from scripts.messenger_candidate_guard import load_manifest_domains

    domains = ["messenger.com", "www.messenger.com"]
    manifest = {
        "service_id": "messenger",
        "assets": [{"type": "domain", "value": value} for value in domains],
    }
    domains_path = tmp_path / "domains.txt"
    domains_path.write_text("\n".join(domains) + "\n", encoding="utf-8")
    assert load_manifest_domains(manifest, domains_path) == domains


def test_load_manifest_domains_fails_closed_on_asset_mismatch(tmp_path: Path):
    from scripts.messenger_candidate_guard import load_manifest_domains

    manifest = {
        "service_id": "messenger",
        "assets": [{"type": "domain", "value": "messenger.com"}],
    }
    domains_path = tmp_path / "domains.txt"
    domains_path.write_text("messenger.com\nwww.messenger.com\n", encoding="utf-8")
    with pytest.raises(ValueError, match="disagree"):
        load_manifest_domains(manifest, domains_path)


def test_load_manifest_domains_rejects_wrong_service_identity(tmp_path: Path):
    from scripts.messenger_candidate_guard import load_manifest_domains

    domains_path = tmp_path / "domains.txt"
    domains_path.write_text("messenger.com\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid service identity"):
        load_manifest_domains(
            {"service_id": "threads", "assets": [{"type": "domain", "value": "messenger.com"}]},
            domains_path,
        )


def test_validate_snapshot_projection_accepts_matching_provenance_and_manifest():
    from scripts.messenger_candidate_guard import validate_snapshot_projection

    domains = ["messenger.com", "www.messenger.com"]
    assets = [{"type": "domain", "value": value} for value in domains]
    evidence = [{"evidence_id": "EV-messenger-001", "authority": "official"}]
    source_policy = {"official_required": True, "allowed_authorities": ["official"]}
    provenance = {
        "schema": "source_provenance_v3",
        "service_id": "messenger",
        "snapshot_id": "snap-messenger-test",
        "content_digest": "c" * 64,
        "evidence_digest": "e" * 64,
        "policy_digest": "p" * 64,
        "generator_digest": "g" * 64,
        "release_digest": "r" * 64,
        "release_identity_version": "2",
        "assets": assets,
        "evidence": evidence,
        "source_policy": source_policy,
    }
    manifest = {
        **provenance,
        "schema": "source_snapshot_v2",
        "domains": domains,
        "release_state": "CANDIDATE",
        "official_extracted": 1,
    }
    validate_snapshot_projection(provenance, manifest)


def test_validate_snapshot_projection_fails_on_digest_mismatch():
    from scripts.messenger_candidate_guard import validate_snapshot_projection

    provenance = {
        "schema": "source_provenance_v3",
        "service_id": "messenger",
        "snapshot_id": "snap-messenger-test",
        "content_digest": "c" * 64,
        "evidence_digest": "e" * 64,
        "policy_digest": "p" * 64,
        "generator_digest": "g" * 64,
        "release_digest": "r" * 64,
        "release_identity_version": "2",
        "assets": [],
        "evidence": [],
        "source_policy": {},
    }
    manifest = {
        **provenance,
        "schema": "source_snapshot_v2",
        "release_digest": "x" * 64,
        "domains": [],
    }
    with pytest.raises(ValueError, match="release_digest"):
        validate_snapshot_projection(provenance, manifest)


def test_validate_snapshot_projection_fails_on_domain_asset_mismatch():
    from scripts.messenger_candidate_guard import validate_snapshot_projection

    domains = ["messenger.com"]
    provenance = {
        "schema": "source_provenance_v3",
        "service_id": "messenger",
        "snapshot_id": "snap-messenger-test",
        "content_digest": "c" * 64,
        "evidence_digest": "e" * 64,
        "policy_digest": "p" * 64,
        "generator_digest": "g" * 64,
        "release_digest": "r" * 64,
        "release_identity_version": "2",
        "assets": [{"type": "domain", "value": "messenger.com"}],
        "evidence": [],
        "source_policy": {},
    }
    manifest = {
        **provenance,
        "schema": "source_snapshot_v2",
        "domains": ["messenger.com", "www.messenger.com"],
    }
    with pytest.raises(ValueError, match="domains disagree"):
        validate_snapshot_projection(provenance, manifest)


def test_validate_snapshot_projection_rejects_wrong_projection_schemas():
    from scripts.messenger_candidate_guard import validate_snapshot_projection

    provenance = {
        "schema": "source_provenance_v3",
        "service_id": "messenger",
        "snapshot_id": "snap-messenger-test",
        "content_digest": "c" * 64,
        "evidence_digest": "e" * 64,
        "policy_digest": "p" * 64,
        "generator_digest": "g" * 64,
        "release_digest": "r" * 64,
        "release_identity_version": "2",
        "assets": [],
        "evidence": [],
        "source_policy": {},
    }
    manifest = {
        **provenance,
        "schema": "source_snapshot_v2",
        "domains": [],
    }
    manifest["schema"] = "wrong_schema"
    with pytest.raises(ValueError, match="not source_snapshot_v2"):
        validate_snapshot_projection(provenance, manifest)


def test_validate_snapshot_projection_accepts_full_source_snapshot_v2_view():
    from scripts.messenger_candidate_guard import validate_snapshot_projection

    domains = ["messenger.com", "www.messenger.com"]
    provenance = {
        "schema": "source_snapshot_v2",
        "service_id": "messenger",
        "snapshot_id": "snap-messenger-full-view",
        "content_digest": "c" * 64,
        "evidence_digest": "e" * 64,
        "policy_digest": "p" * 64,
        "generator_digest": "g" * 64,
        "release_digest": "r" * 64,
        "release_identity_version": "2",
        "created_at": "2026-12-12T00:00:00Z",
        "parser_version": "domain-extractor-v4",
        "generator_version": "3.1.0",
        "service_config_digest": "s" * 64,
        "source_count": 1,
        "official_source_count": 1,
        "domain_count": 2,
        "official_extracted": 2,
        "trusted_extracted": 2,
        "unverified_candidate_count": 0,
        "unverified_candidate_domains": [],
        "domains": domains,
        "assets": [{"type": "domain", "value": value} for value in domains],
        "evidence": [{"evidence_id": "EV-messenger-001", "authority": "official"}],
        "source_policy": {"official_required": True, "allowed_authorities": ["official"]},
        "source_bindings": [{"url": "https://www.messenger.com/", "adapter": "official_web"}],
        "previous_domain_count": 2,
        "change_assessment": {"status": "OK", "removal_ratio": 0.0, "growth_ratio": 0.0},
        "domain_diff": {"added": [], "removed": []},
        "errors": [],
        "release_state": "CANDIDATE",
        "release_reasons": [],
        "last_known_good": False,
    }
    validate_snapshot_projection(provenance, dict(provenance))


def test_validate_snapshot_projection_rejects_full_v2_field_mismatch():
    from scripts.messenger_candidate_guard import validate_snapshot_projection

    provenance = {
        "schema": "source_snapshot_v2",
        "service_id": "messenger",
        "snapshot_id": "snap-messenger-full-view",
        "content_digest": "c" * 64,
        "evidence_digest": "e" * 64,
        "policy_digest": "p" * 64,
        "generator_digest": "g" * 64,
        "release_digest": "r" * 64,
        "release_identity_version": "2",
        "assets": [{"type": "domain", "value": "messenger.com"}],
        "evidence": [],
        "source_policy": {},
        "domains": ["messenger.com"],
        "errors": [],
        "release_state": "CANDIDATE",
    }
    manifest = dict(provenance)
    provenance["release_state"] = "REVIEW"
    with pytest.raises(ValueError, match="release_state"):
        validate_snapshot_projection(provenance, manifest)
