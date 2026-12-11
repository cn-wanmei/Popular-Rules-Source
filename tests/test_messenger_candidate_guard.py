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
