from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_SOURCE = "https://docs.oracle.com/en-us/iaas/jms/doc/public-api-oracle-java-releases.html"
EXPECTED_EXACT = {"java.oraclecloud.com"}


def _yaml(path: str) -> dict:
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8")) or {}


def _asset_entries() -> tuple[set[str], set[str]]:
    lines = (ROOT / "self_built" / "java" / "domains.list").read_text(encoding="utf-8").splitlines()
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


def test_oracle_java_public_release_api_uses_one_exact_official_host_and_stays_review() -> None:
    service = _yaml("config/services.yaml")["services"]["java"]
    candidate = _yaml("config/self_built_services.yaml")["services"]["java"]
    state = _yaml("config/source_canary_state.yaml")["services"]["java"]
    wave = _yaml("config/p1_p2_self_built_official_wave.yaml")["services"]["java"]

    assert service["official_sources"] == [OFFICIAL_SOURCE]
    assert service["source_bindings"] == [{"url": OFFICIAL_SOURCE, "adapter": "self_built"}]
    assert set(service["allowed_host_exact"]) == EXPECTED_EXACT
    assert service["allowed_host_suffixes"] == []
    assert service["coverage"]["domain"] == "review"
    assert service["boundary"]["shared_infrastructure_allowed"] is False
    assert service["source_policy"]["official_required"] is True

    assert candidate["mode"] == "official_web"
    assert candidate["official_sources"] == [OFFICIAL_SOURCE]
    assert set(candidate["allowed_host_exact"]) == EXPECTED_EXACT
    assert candidate["allowed_host_suffixes"] == []
    assert candidate["upstream_binding"] is None
    assert candidate["current_state"] == "review"

    assert state == {
        "state": "review",
        "enabled": True,
        "reason": "p2_oracle_java_public_release_api_2026-12-18",
        "last_transition": "2026-12-18",
    }
    assert wave["provider"] == "oracle"
    assert wave["phase"] == "P2"
    assert set(wave["exact"]) == EXPECTED_EXACT
    assert wave["suffix"] == []

    assert _asset_entries() == (EXPECTED_EXACT, set())


def test_oracle_java_download_cdn_is_not_broadened_into_java_routing() -> None:
    lines = (ROOT / "self_built" / "java" / "domains.list").read_text(encoding="utf-8")
    assert "DOMAIN-SUFFIX,oraclecloud.com" not in lines
    assert "DOMAIN-SUFFIX,oracle.com" not in lines
    assert "DOMAIN,download.oracle.com" not in lines
    assert "DOMAIN-SUFFIX,download.oracle.com" not in lines
