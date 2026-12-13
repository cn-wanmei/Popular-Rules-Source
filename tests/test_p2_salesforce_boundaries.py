from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_SUFFIXES = {
    "slack": {"slack.com"},
    "heroku": set(),
}

EXPECTED_HOSTS = {
    "slack": {
        "app.slack.com",
        "my.slack.com",
        "wss-backup.slack.com",
        "wss-mobile.slack.com",
        "wss-primary.slack.com",
    },
    "heroku": {
        "api.heroku.com",
        "dashboard.heroku.com",
        "devcenter.heroku.com",
        "www.heroku.com",
    },
}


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


def test_salesforce_p2_children_are_independent_review_services_with_exact_hosts():
    services = _yaml("config/services.yaml")["services"]
    catalog = _yaml("config/self_built_services.yaml")["services"]
    lifecycle = _yaml("config/source_canary_state.yaml")["services"]
    wave = _yaml("config/p1_p2_self_built_official_wave.yaml")["services"]
    program = _yaml("config/service_completion_program.yaml")
    adapters = _yaml("config/source_adapters.yaml").get("services", {})

    salesforce_tree = set(program["phases"]["P2_candidate_service_trees"]["salesforce"])
    assert {"slack", "heroku"} <= salesforce_tree
    assert {"slack", "heroku"} <= set(wave)
    assert {"slack", "heroku"} <= set(services)
    assert {"slack", "heroku"} <= set(catalog)
    assert {"slack", "heroku"} <= set(lifecycle)

    for service_id, expected_hosts in EXPECTED_HOSTS.items():
        service = services[service_id]
        candidate = catalog[service_id]
        state = lifecycle[service_id]
        assert service["ecosystem"] == "salesforce"
        assert set(service["allowed_host_exact"]) == expected_hosts
        assert set(service.get("allowed_host_suffixes", [])) == EXPECTED_SUFFIXES[service_id]
        assert service["source_policy"]["official_required"] is True
        assert service["source_policy"]["allowed_authorities"] == ["official"]
        assert service["boundary"]["shared_infrastructure_allowed"] is False
        assert service["source_bindings"] == [
            {"url": service["official_sources"][0], "adapter": "self_built"}
        ]

        assert candidate["mode"] == "official_web"
        assert candidate["current_state"] == "review"
        assert candidate["allowed_host_exact"] == service["allowed_host_exact"]
        assert set(candidate.get("allowed_host_suffixes", [])) == EXPECTED_SUFFIXES[service_id]
        assert state == {
            "state": "review",
            "enabled": True,
            "reason": "p2_salesforce_independent_service_candidate_2026-12-13",
            "last_transition": "2026-12-13",
        }

        assert wave[service_id]["provider"] == "salesforce"
        assert wave[service_id]["phase"] == "P2"
        assert set(wave[service_id]["exact"]) == expected_hosts
        assert set(wave[service_id].get("suffix", [])) == EXPECTED_SUFFIXES[service_id]
        assert _asset_entries(service_id) == (expected_hosts, EXPECTED_SUFFIXES[service_id])

        # Explicit service bindings select self_built without a global adapter-map change.
        assert service_id not in adapters

    heroku_hosts = EXPECTED_HOSTS["heroku"]
    assert not ({"herokuapp.com", "herokudns.com", "herokuspace.com"} & heroku_hosts)
    assert "slack-core.com" not in EXPECTED_HOSTS["slack"]
    assert "slack-edge.com" not in EXPECTED_HOSTS["slack"]
