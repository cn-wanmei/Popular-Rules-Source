#!/usr/bin/env python3
"""Validate and preserve Messenger's existing exact domain boundary."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def _domain_assets(provenance: dict[str, Any]) -> list[str]:
    assets = provenance.get("assets") or []
    if not isinstance(assets, list):
        raise ValueError("Messenger provenance assets must be a list")
    return sorted({
        str(item.get("value") or "").strip().lower()
        for item in assets
        if isinstance(item, dict)
        and item.get("type") == "domain"
        and str(item.get("value") or "").strip()
    })


def load_manifest_domains(provenance: dict[str, Any], domains_path: Path) -> list[str]:
    """Read a generated domains.txt and require exact agreement with provenance assets."""
    if not isinstance(provenance, dict) or provenance.get("service_id") != "messenger":
        raise ValueError("generated Messenger provenance has an invalid service identity")
    if not domains_path.is_file():
        raise ValueError("generated Messenger domains.txt is missing")

    file_domains = sorted({
        line.strip().lower()
        for line in domains_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    })
    asset_domains = _domain_assets(provenance)

    if not file_domains:
        raise ValueError("generated Messenger domain boundary is empty")
    if not asset_domains:
        raise ValueError("generated Messenger provenance has no domain assets")
    if file_domains != asset_domains:
        missing_from_file = sorted(set(asset_domains) - set(file_domains))
        missing_from_provenance = sorted(set(file_domains) - set(asset_domains))
        raise ValueError(
            "generated Messenger domains.txt and provenance assets disagree: "
            f"missing_from_file={missing_from_file}, "
            f"missing_from_provenance={missing_from_provenance}"
        )
    return file_domains


def validate_snapshot_projection(
    provenance: dict[str, Any],
    snapshot_manifest: dict[str, Any],
) -> None:
    """Require source_provenance_v3 to match its source_snapshot_v2 manifest."""
    if not isinstance(provenance, dict) or provenance.get("service_id") != "messenger":
        raise ValueError("Messenger provenance has an invalid service identity")
    if not isinstance(snapshot_manifest, dict) or snapshot_manifest.get("service_id") != "messenger":
        raise ValueError("Messenger snapshot manifest has an invalid service identity")

    provenance_schema = provenance.get("schema")
    if provenance_schema not in {"source_provenance_v3", "source_snapshot_v2"}:
        raise ValueError("Messenger provenance schema is not a supported Source schema")
    if snapshot_manifest.get("schema") != "source_snapshot_v2":
        raise ValueError("Messenger snapshot manifest schema is not source_snapshot_v2")

    shared_fields = (
        "service_id",
        "snapshot_id",
        "content_digest",
        "evidence_digest",
        "policy_digest",
        "generator_digest",
        "release_digest",
        "release_identity_version",
    )
    for field in shared_fields:
        if provenance.get(field) != snapshot_manifest.get(field):
            raise ValueError(f"Messenger provenance/snapshot manifest mismatch for {field}")

    for field in ("assets", "evidence", "source_policy"):
        if provenance.get(field) != snapshot_manifest.get(field):
            raise ValueError(f"Messenger provenance/snapshot manifest mismatch for {field}")

    projected_domains = _domain_assets(provenance)
    manifest_domains = sorted({
        str(value).strip().lower()
        for value in (snapshot_manifest.get("domains") or [])
        if str(value).strip()
    })
    if projected_domains != manifest_domains:
        raise ValueError("Messenger provenance assets and snapshot manifest domains disagree")

    # Depending on whether the generated view reuses an existing immutable
    # snapshot or materializes a new identity, the generated provenance path
    # can contain either the compact v3 projection or the full v2 manifest.
    if provenance_schema == "source_snapshot_v2":
        full_fields = (
            "created_at",
            "parser_version",
            "generator_version",
            "service_config_digest",
            "source_count",
            "official_source_count",
            "domain_count",
            "official_extracted",
            "trusted_extracted",
            "unverified_candidate_count",
            "unverified_candidate_domains",
            "domains",
            "source_bindings",
            "previous_domain_count",
            "change_assessment",
            "domain_diff",
            "errors",
            "release_state",
            "release_reasons",
            "last_known_good",
        )
        for field in full_fields:
            if provenance.get(field) != snapshot_manifest.get(field):
                raise ValueError(f"Messenger generated snapshot and persisted snapshot mismatch for {field}")


def load_previous_domains(repo_root: Path) -> list[str]:
    """Read domains.txt and require exact agreement with provenance assets."""
    directory = repo_root / "generated" / "source" / "messenger"
    provenance_path = directory / "provenance.json"
    domains_path = directory / "domains.txt"

    if not provenance_path.is_file():
        raise ValueError("existing Messenger provenance is required for a bounded candidate refresh")
    if not domains_path.is_file():
        raise ValueError("existing Messenger domains.txt is required for a bounded candidate refresh")

    try:
        provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("existing Messenger provenance is not valid JSON") from exc
    if not isinstance(provenance, dict) or provenance.get("service_id") != "messenger":
        raise ValueError("existing Messenger provenance has an invalid service identity")

    file_domains = sorted({
        line.strip().lower()
        for line in domains_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    })
    asset_domains = _domain_assets(provenance)

    if not file_domains:
        raise ValueError("existing Messenger domain boundary is empty; stop for manual review")
    if not asset_domains:
        raise ValueError("existing Messenger provenance has no domain assets; stop for manual review")
    if file_domains != asset_domains:
        missing_from_file = sorted(set(asset_domains) - set(file_domains))
        missing_from_provenance = sorted(set(file_domains) - set(asset_domains))
        raise ValueError(
            "Messenger domains.txt and provenance assets disagree: "
            f"missing_from_file={missing_from_file}, "
            f"missing_from_provenance={missing_from_provenance}"
        )
    return file_domains


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    try:
        domains = load_previous_domains(args.repo_root)
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc

    args.output.write_text(
        json.dumps(domains, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"service_id": "messenger", "preserved_domain_count": len(domains), "domains": domains}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
