from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

EXPECTED = {
    "trello": {
        "exact": {"a.trellocdn.com"},
        "suffixes": {"trello.com", "trello.services", "trellostatus.com", "butlerfortrello.com"},
    },
    "loom": {"exact": set(), "suffixes": {"loom.com"}},
    "statuspage": {"exact": set(), "suffixes": {"statuspage.io"}},
}

NON_ROUTABLE = {"jira", "confluence", "jira-service-management", "compass"}


def _yaml(path: str) -> dict:
    return yaml.safe_load((ROOT / path).read_text(encoding="utf-8")) or {}


def _asset_entries(service_id: str) -> tuple[set[str], set[str]]:
    lines = (ROOT / "self_built" / service_id / "domains.list").read_text(encoding="utf-8").splitlines()
    exact = set()
    suffixes = set()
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


def test_atlassian_independent_children_are_review_only_and_host_scoped():
    services = _yaml("config/services.yaml")["services"]
    catalog = _yaml("config/self_built_services.yaml")["services"]
    lifecycle = _yaml("config/source_canary_state.yaml")["services"]
    wave = _yaml("config/p1_p2_self_built_official_wave.yaml")["services"]
    program = _yaml("config/service_completion_program.yaml")
    adapters = _yaml("config/source_adapters.yaml").get("services", {})

    atlassian_tree = set(program["phases"]["P2_candidate_service_trees"]["atlassian"])
    assert set(EXPECTED) <= atlassian_tree

    for service_id, expected in EXPECTED.items():
        service = services[service_id]
        candidate = catalog[service_id]
        state = lifecycle[service_id]
        assert service["ecosystem"] == "atlassian"
        assert set(service["allowed_host_exact"]) == expected["exact"]
        assert set(service.get("allowed_host_suffixes", [])) == expected["suffixes"]
        assert service["source_policy"]["official_required"] is True
        assert service["source_policy"]["allowed_authorities"] == ["official"]
        assert service["boundary"]["shared_infrastructure_allowed"] is False
        assert service["source_bindings"] == [
            {"url": service["official_sources"][0], "adapter": "self_built"}
        ]

        assert candidate["mode"] == "official_web"
        assert candidate["current_state"] == "review"
        assert candidate["allowed_host_exact"] == service["allowed_host_exact"]
        assert set(candidate.get("allowed_host_suffixes", [])) == expected["suffixes"]
        assert state == {
            "state": "review",
            "enabled": True,
            "reason": "p2_atlassian_independent_service_candidates_2026-12-15",
            "last_transition": "2026-12-15",
        }

        assert wave[service_id]["provider"] == "atlassian"
        assert wave[service_id]["phase"] == "P2"
        assert set(wave[service_id]["exact"]) == expected["exact"]
        assert set(wave[service_id].get("suffix", [])) == expected["suffixes"]
        assert _asset_entries(service_id) == (expected["exact"], expected["suffixes"])
        assert service_id not in adapters

        # Shared identity, login, API gateway, and third-party storage are not
        # assigned to these product-specific service rules.
        all_hosts = expected["exact"] | expected["suffixes"]
        assert not ({"atlassian.net", "atlassian.com", "api.atlassian.com", "object-store.atlassian.com"} & all_hosts)
        assert not ({"amazonaws.com", "s3.amazonaws.com", "braintreegateway.com", "dropbox.com"} & all_hosts)


def test_shared_atlassian_products_remain_non_routable_not_duplicated():
    candidates = _yaml("config/non_routable_candidates.yaml")["candidates"]
    for service_id in NON_ROUTABLE:
        item = candidates[service_id]
        assert item["status"] == "review"
        assert item["disposition"] == "shared_atlassian_host_and_api_surface_no_product_specific_host_proven"
        assert item["allowed_host_exact"] == []
        assert item["allowed_host_suffixes"] == []
        assert item["rationale"].strip()
        assert item["next_action"].startswith("require_")

    # Bitbucket is already a separate Source service and is not re-created here.
    services = _yaml("config/services.yaml")["services"]
    assert "bitbucket" in services
