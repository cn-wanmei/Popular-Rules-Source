from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import yaml

from source_engine.normalize import host_allowed

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_HOSTS = {
    "primevideo": {"www.primevideo.com"},
    "twitch": {
        "twitch.tv",
        "www.twitch.tv",
        "auth.twitch.tv",
        "dashboard.twitch.tv",
        "help.twitch.tv",
        "appeals.twitch.tv",
    },
    "kindle": {"read.amazon.com"},
    "amazonpay": {"pay.amazon.com"},
    "imdb": {"www.imdb.com"},
    "facebook": {"www.facebook.com"},
    "instagram": {"www.instagram.com"},
    "whatsapp": {"www.whatsapp.com"},
    "threads": {"www.threads.com"},
    "meta-ai": {"meta.ai"},
    "horizon": {"horizon.meta.com"},
}
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_p2_amazon_meta_host_boundaries_have_positive_and_negative_runtime_probes():
    services = _yaml(ROOT / "config/services.yaml")["services"]
    all_candidate_hosts = set().union(*EXPECTED_HOSTS.values())

    for service_id, expected_hosts in EXPECTED_HOSTS.items():
        service = services[service_id]
        exact = tuple(service.get("allowed_host_exact", []))
        suffixes = tuple(service.get("allowed_host_suffixes", []))

        assert set(exact) == expected_hosts
        assert suffixes == ()

        # Positive probes: only the service's explicitly documented exact hosts pass.
        for host in expected_hosts:
            assert host_allowed(host, exact, suffixes), (service_id, host)

        # Negative probes: another service's host, or a subdomain extension, cannot
        # leak across service ownership boundaries.
        for host in all_candidate_hosts - expected_hosts:
            assert not host_allowed(host, exact, suffixes), (service_id, host)

        for host in expected_hosts:
            assert not host_allowed(f"evil.{host}", exact, suffixes), (service_id, host)


def test_p2_amazon_meta_candidate_snapshots_have_auditable_official_evidence_and_checksums():
    services = _yaml(ROOT / "config/services.yaml")["services"]
    lifecycle = _json(ROOT / "reports/generated/lifecycle.json")["services"]

    for service_id, expected_hosts in EXPECTED_HOSTS.items():
        service_config = services[service_id]
        lifecycle_row = lifecycle[service_id]
        assert lifecycle_row["state"] == "review"
        assert lifecycle_row["enabled"] is True

        snapshot_id = lifecycle_row["snapshot_id"]
        snapshot_dir = ROOT / "snapshots" / snapshot_id
        release_dir = ROOT / "releases" / service_id / snapshot_id
        manifest = _json(snapshot_dir / "manifest.json")
        provenance = _json(snapshot_dir / "provenance.json")
        snapshot_content = _json(snapshot_dir / "snapshot_content.json")
        checksums = _json(snapshot_dir / "checksums.json")
        release = _json(release_dir / "release.json")

        assert manifest["schema"] == "source_snapshot_v2"
        assert manifest["service_id"] == service_id
        assert manifest["snapshot_id"] == snapshot_id
        assert manifest["release_state"] == "CANDIDATE"
        assert manifest["release_digest"] == lifecycle_row["release_digest"]
        assert manifest["errors"] == []
        assert manifest["unverified_candidate_count"] == 0
        assert manifest["unverified_candidate_domains"] == []

        domains = (snapshot_dir / "domains.txt").read_text(encoding="utf-8").splitlines()
        assert domains == manifest["domains"]
        assert set(domains) <= expected_hosts

        official_sources = set(service_config.get("official_sources", []))
        assert official_sources
        evidence = manifest["evidence"]
        assert evidence
        evidence_ids = set()
        evidence_hashes = set()
        for item in evidence:
            assert item["service_id"] == service_id
            assert item["authority"] == "official"
            assert item["confidence"] == "high"
            assert item["strength"] == "S3"
            assert item["status"] == "verified"
            assert item["source_url"] in official_sources
            assert item["resolved_url"]
            assert item["retrieved_at"]
            assert _SHA256_RE.fullmatch(item["content_hash"])
            evidence_ids.add(item["evidence_id"])
            evidence_hashes.add(item["content_hash"])

        for asset in manifest["assets"]:
            assert asset["service_id"] == service_id
            assert asset["classification"] == "service"
            assert asset["type"] == "domain"
            assert asset["value"] in domains
            assert set(asset["evidence_ids"]) <= evidence_ids

        assert snapshot_content["schema"] == "source_snapshot_content_v2"
        assert snapshot_content["service_id"] == service_id
        # snapshot_content_v2 identifies the snapshot through its immutable directory
        # and content digest; snapshot_id is carried by manifest/provenance, not this schema.
        assert snapshot_content["content_digest"] == manifest["content_digest"]
        assert set(snapshot_content["source_hashes"]) == evidence_hashes

        assert provenance["schema"] == "source_provenance_v3"
        assert provenance["service_id"] == service_id
        assert provenance["snapshot_id"] == snapshot_id
        assert provenance["content_digest"] == manifest["content_digest"]
        assert provenance["evidence_digest"] == manifest["evidence_digest"]
        assert provenance["release_digest"] == manifest["release_digest"]

        assert release["service_id"] == service_id
        assert release["snapshot_id"] == snapshot_id
        assert release["content_digest"] == manifest["content_digest"]
        assert release["evidence_digest"] == manifest["evidence_digest"]
        assert release["release_digest"] == manifest["release_digest"]
        assert release["validation"]["release_state"] == "CANDIDATE"
        assert release["validation"]["errors"] == []

        # Verify the bytes stored in the immutable snapshot, not just digest strings.
        for filename, expected_digest in checksums.items():
            actual_digest = hashlib.sha256((snapshot_dir / filename).read_bytes()).hexdigest()
            assert actual_digest == expected_digest, (service_id, filename)
        assert release["checksums"] == checksums
