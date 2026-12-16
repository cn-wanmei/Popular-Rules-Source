from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_EXACT = {
    "webservices.netsuite.com",
    "rest.netsuite.com",
    "system.netsuite.com",
}
OFFICIAL_SOURCES = {
    "https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/article_7094653807.html",
    "https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_1498251763.html",
    "https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_1546938065.html",
}


def _yaml(path: str) -> dict:
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8")) or {}


def _asset_entries() -> tuple[set[str], set[str]]:
    lines = (ROOT / "self_built" / "netsuite" / "domains.list").read_text(encoding="utf-8").splitlines()
    exact: set[str] = set()
    suffixes: set[str] = set()
    for raw in lines:
        line = raw.strip()
        prefix, separator, value = line.partition(",")
        if not separator:
            continue
        if prefix.upper() == "DOMAIN":
            exact.add(value.strip())
        elif prefix.upper() == "DOMAIN-SUFFIX":
            suffixes.add(value.strip())
    return exact, suffixes


def test_netsuite_uses_only_official_exact_discovery_hosts_and_stays_review() -> None:
    service = _yaml("config/services.yaml")["services"]["netsuite"]
    candidate = _yaml("config/self_built_services.yaml")["services"]["netsuite"]
    state = _yaml("config/source_canary_state.yaml")["services"]["netsuite"]
    wave = _yaml("config/p1_p2_self_built_official_wave.yaml")["services"]["netsuite"]

    assert set(service["official_sources"]) == OFFICIAL_SOURCES
    assert set(service["allowed_host_exact"]) == EXPECTED_EXACT
    assert service["allowed_host_suffixes"] == []
    assert service["coverage"]["domain"] == "review"
    assert service["boundary"]["shared_infrastructure_allowed"] is False
    assert service["source_bindings"] == [
        {"url": "https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/article_7094653807.html", "adapter": "self_built"}
    ]

    assert candidate["mode"] == "official_web"
    assert candidate["current_state"] == "review"
    assert set(candidate["allowed_host_exact"]) == EXPECTED_EXACT
    assert candidate["allowed_host_suffixes"] == []
    assert candidate["upstream_binding"] is None

    assert state == {
        "state": "review",
        "enabled": True,
        "reason": "p2_oracle_netsuite_service_tree_2026-12-17",
        "last_transition": "2026-12-17",
    }
    assert wave["provider"] == "oracle"
    assert wave["phase"] == "P2"
    assert set(wave["exact"]) == EXPECTED_EXACT
    assert not wave.get("suffix")

    assert _asset_entries() == (EXPECTED_EXACT, set())


def test_netsuite_account_specific_domains_are_non_routable_not_wildcarded() -> None:
    item = _yaml("config/non_routable_candidates.yaml")["candidates"]["netsuite-account-domains"]
    assert item["status"] == "review"
    assert item["disposition"] == "tenant_specific_account_domains_not_generically_routable"
    assert item["allowed_host_exact"] == []
    assert item["allowed_host_suffixes"] == []
    assert "do not construct" in item["rationale"].lower()
    assert item["next_action"].startswith("require_")

    # The candidate must never turn account-specific service URLs into a suffix rule.
    lines = (ROOT / "self_built" / "netsuite" / "domains.list").read_text(encoding="utf-8")
    assert "DOMAIN-SUFFIX,netsuite.com" not in lines
    assert "*.netsuite.com" not in lines
