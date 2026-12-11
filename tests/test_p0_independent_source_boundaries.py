from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from source_engine.extract import extract_domains
from source_engine.normalize import host_allowed


ROOT = Path(__file__).resolve().parents[1]
SERVICE_IDS = ("bitbucket", "npm", "pypi")
EXPECTED_LIFECYCLE_STATES = {
    "bitbucket": "verified",
    "npm": "review",
    "pypi": "review",
}


def _yaml(path: str):
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8"))


def _services():
    return _yaml("config/services.yaml")["services"]


def _fixture_bytes() -> bytes:
    return (ROOT / "tests/fixtures/p0_independent_source_boundaries.html").read_bytes()


def test_p0_services_have_explicit_official_bindings_and_exact_boundaries():
    services = _services()
    lifecycle = _yaml("config/source_canary_state.yaml")["services"]

    for service_id in SERVICE_IDS:
        cfg = services[service_id]
        assert cfg["official_sources"]
        assert [item["url"] for item in cfg["source_bindings"]] == cfg["official_sources"]
        assert {item["adapter"] for item in cfg["source_bindings"]} == {"official_web"}
        assert cfg["allowed_host_exact"]
        assert cfg["allowed_host_suffixes"] == []
        assert cfg["source_policy"] == {
            "official_required": True,
            "allowed_authorities": ["official"],
            "min_confidence": "high",
        }
        assert cfg["boundary"]["shared_infrastructure_allowed"] is False
        assert cfg["boundary"]["mode"] == "configured"
        assert lifecycle[service_id]["state"] == EXPECTED_LIFECYCLE_STATES[service_id]
        assert lifecycle[service_id]["enabled"] is True
        assert lifecycle[service_id]["state"] != "production"

    # This one-service verified transition is backed by the dated review record.
    # npm and PyPI intentionally remain in review; this is not a bulk promotion.
    assert lifecycle["bitbucket"]["reason"] == (
        "independent_official_evidence_qualification_2026-12-12"
    )


def test_p0_services_are_not_added_to_the_default_durable_batch():
    policy = _yaml("config/durable_release_policy.yaml")
    default_batch = set(policy["default_processing_batch"])
    assert not (set(SERVICE_IDS) & default_batch)


@pytest.mark.parametrize("service_id", SERVICE_IDS)
def test_official_boundary_fixture_extracts_only_approved_hosts(service_id: str):
    cfg = _services()[service_id]
    actual = set(
        extract_domains(
            _fixture_bytes(),
            "text/html",
            cfg["official_sources"][0],
            tuple(cfg["allowed_host_exact"]),
            tuple(cfg["allowed_host_suffixes"]),
        )
    )
    assert actual == set(cfg["allowed_host_exact"])


@pytest.mark.parametrize(
    ("service_id", "rejected_hosts"),
    [
        ("bitbucket", (
            "evil.bitbucket.org",
            "bitbucket.org.attacker.example",
            "api.bitbucket.org.attacker.example",
            "cloudfront.net",
            "atlassian.com",
        )),
        ("npm", (
            "evil.npmjs.com",
            "registry.npmjs.org.attacker.example",
            "docs.npmjs.com",
            "npm-mirror.example",
        )),
        ("pypi", (
            "dev.pypi.org",
            "blog.pypi.org",
            "files.pythonhosted.org.attacker.example",
            "other.pythonhosted.org",
            "fastly.net",
            "amazonaws.com",
            "backblazeb2.com",
        )),
    ],
)
def test_exact_service_boundary_rejects_suffixes_and_shared_hosts(service_id, rejected_hosts):
    cfg = _services()[service_id]
    exact = tuple(cfg["allowed_host_exact"])
    suffixes = tuple(cfg["allowed_host_suffixes"])
    for host in rejected_hosts:
        assert not host_allowed(host, exact, suffixes), (service_id, host)


@pytest.mark.parametrize("service_id", SERVICE_IDS)
def test_empty_official_evidence_produces_no_domains(service_id: str):
    cfg = _services()[service_id]
    assert extract_domains(
        b"<html><body>no service endpoints here</body></html>",
        "text/html",
        cfg["official_sources"][0],
        tuple(cfg["allowed_host_exact"]),
        tuple(cfg["allowed_host_suffixes"]),
    ) == []


@pytest.mark.parametrize("service_id", SERVICE_IDS)
@pytest.mark.parametrize("failure_mode", ("fetch_error", "empty_response"))
def test_new_official_services_fail_closed_when_sources_are_unusable(
    monkeypatch, tmp_path, service_id: str, failure_mode: str
):
    from source_engine import build as build_module
    from source_engine.adapters import AdapterExtraction

    services = _services()
    target_services = {key: services[key] for key in SERVICE_IDS}
    monkeypatch.chdir(tmp_path)
    (tmp_path / "VERSION").write_text("0.5.0\n", encoding="utf-8")
    monkeypatch.setattr(
        build_module, "load_services",
        lambda path="config/services.yaml": {"services": target_services},
    )

    def fake_load_yaml(path: str):
        if "source_adapters" in path:
            return {
                "runtime": {
                    "timeout_seconds": 1,
                    "retry_attempts": 1,
                    "retry_backoff_seconds": 0,
                    "max_bytes": 1024,
                    "user_agent": "test",
                }
            }
        return {
            "thresholds": {
                "max_removal_ratio": 0.5,
                "max_growth_ratio_without_review": 5.0,
            }
        }

    monkeypatch.setattr(build_module, "load_yaml", fake_load_yaml)
    monkeypatch.setattr(build_module, "adapter_names_for", lambda _: ["official_web"])

    def unusable_source(**kwargs):
        if failure_mode == "fetch_error":
            raise RuntimeError("official source unavailable")
        return AdapterExtraction((), {
            "source_method": "official_web",
            "source_type": "official_web",
            "authority": "official",
            "parser_version": "domain-extractor-v4",
            "confidence": "high",
            "strength": "S3",
            "status": "verified",
            "source_url": kwargs["source_url"],
            "resolved_url": kwargs["source_url"],
            "retrieved_at": "2026-12-03T00:00:00+00:00",
            "content_hash": "a" * 64,
            "domains_extracted": 0,
        })

    monkeypatch.setattr(build_module, "extract_with_adapter", unusable_source)
    monkeypatch.setattr(build_module, "load_exclusion_suffixes", lambda: ())
    monkeypatch.setattr(build_module, "filter_revoked", lambda _service, values: values)
    monkeypatch.setattr(build_module, "load_service_overrides", lambda _service: [])
    monkeypatch.setattr(
        build_module, "apply_overrides",
        lambda domains, *args, **kwargs: domains,
    )
    generator_inputs = {
        "code_inputs": {
            path: "a" * 64 for path in build_module.GENERATOR_CODE_INPUTS
        },
        "config_inputs": {
            path: "b" * 64 for path in build_module.GENERATOR_CONFIG_INPUTS
        },
    }
    monkeypatch.setattr(
        build_module, "_generator_input_digests", lambda: generator_inputs
    )
    monkeypatch.setattr(
        build_module, "_generator_digest", lambda _inputs=None: "c" * 64
    )

    result = build_module.build_service(service_id)
    assert result["release_state"] == "BLOCKED"
    assert result["domain_count"] == 0
    assert not result["domains"]
    if failure_mode == "fetch_error":
        assert result["errors"]
        assert "source_fetch_degraded" in result["release_reasons"]
    else:
        assert not result["errors"]
        assert "empty_domain_output" in result["release_reasons"]
