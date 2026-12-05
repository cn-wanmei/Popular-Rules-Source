from __future__ import annotations

from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_HOSTS = ["account.xiaomi.com", "id.mi.com", "www.account.xiaomi.com"]


def _yaml(path: str) -> dict:
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8")) or {}


def test_mi_account_is_an_independent_xiaomi_service() -> None:
    services = _yaml("config/services.yaml")["services"]
    self_built = _yaml("config/self_built_services.yaml")["services"]
    lifecycle = _yaml("config/source_canary_state.yaml")["services"]
    wave = _yaml("config/p1_p2_self_built_official_wave.yaml")["services"]
    completion = _yaml("config/service_completion_program.yaml")
    adapters = _yaml("config/source_adapters.yaml")

    account = services["mi-account"]
    assert account["ecosystem"] == "xiaomi"
    assert account["allowed_host_exact"] == EXPECTED_HOSTS
    assert account["allowed_host_suffixes"] == []
    assert account["boundary"]["shared_infrastructure_allowed"] is False
    assert account["source_policy"]["official_required"] is True

    assert self_built["mi-account"]["current_state"] == "review"
    assert self_built["mi-account"]["allowed_host_exact"] == EXPECTED_HOSTS
    assert lifecycle["mi-account"]["state"] == "review"
    assert lifecycle["mi-account"]["enabled"] is True
    assert wave["mi-account"]["exact"] == EXPECTED_HOSTS
    assert wave["mi-account"]["phase"] == "P1"
    assert "mi-account" in completion["verified_priority_wave"]["p1"]

    # The service uses the default official_web adapter; do not edit the global
    # adapter map, which would trigger an unscoped bridge matrix.
    assert "mi-account" not in (adapters.get("services") or {})


def test_mi_account_domains_exclude_cloud_and_home_hosts() -> None:
    lines = (ROOT / "self_built/mi-account/domains.list").read_text(encoding="utf-8").splitlines()
    domains = sorted(
        line.split(",", 1)[1].strip()
        for line in lines
        if line.strip().upper().startswith("DOMAIN,")
    )
    assert domains == EXPECTED_HOSTS
    assert "i.mi.com" not in domains
    assert "home.mi.com" not in domains
    assert "static.account.xiaomi.com" not in domains


def test_account_official_sources_are_distinct_from_mi_cloud_and_mi_home() -> None:
    services = _yaml("config/services.yaml")["services"]
    assert services["mi-account"]["official_sources"] == [
        "https://account.xiaomi.com/helpcenter/faq/en_US/01.guide/02.login/faq-1",
        "https://static.account.xiaomi.com/html/agreement/user/en_US.html",
    ]
    assert services["mi-cloud"]["allowed_host_exact"] == ["i.mi.com"]
    assert services["mihome"]["allowed_host_exact"] == ["home.mi.com"]
