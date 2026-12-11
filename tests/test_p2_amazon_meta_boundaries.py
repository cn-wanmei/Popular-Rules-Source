from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ROUTABLE_IDS = {
    "primevideo", "twitch", "kindle", "amazonpay", "imdb",
    "facebook", "instagram", "whatsapp", "threads", "meta-ai", "horizon",
}
EXPECTED_HOSTS = {
    "primevideo": {"www.primevideo.com"},
    "twitch": {"twitch.tv", "www.twitch.tv", "auth.twitch.tv", "dashboard.twitch.tv", "help.twitch.tv", "appeals.twitch.tv"},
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


def _yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def test_p2_amazon_meta_service_tree_uses_exact_hosts_and_review_lifecycle():
    services = _yaml(ROOT / "config/services.yaml")["services"]
    self_built = _yaml(ROOT / "config/self_built_services.yaml")["services"]
    lifecycle = _yaml(ROOT / "config/source_canary_state.yaml")["services"]

    assert ROUTABLE_IDS <= set(services)
    assert ROUTABLE_IDS <= set(self_built)
    assert ROUTABLE_IDS <= set(lifecycle)

    assert services["meta-ai"]["source_bindings"] == [
        {"url": "https://ai.meta.com/meta-ai/assistant/", "adapter": "official_web"}
    ]

    for service_id, expected in EXPECTED_HOSTS.items():
        service = services[service_id]
        catalog = self_built[service_id]
        assert set(service["allowed_host_exact"]) == expected
        assert service.get("allowed_host_suffixes", []) == []
        assert service["source_policy"]["official_required"] is True
        assert service["boundary"]["shared_infrastructure_allowed"] is False
        assert catalog["mode"] == "official_web"
        assert set(catalog["allowed_host_exact"]) == expected
        assert lifecycle[service_id]["state"] == "review"
        assert lifecycle[service_id]["enabled"] is True

    non_routable = _yaml(ROOT / "config/non_routable_candidates.yaml")["candidates"]
    assert "quest" not in services
    assert "quest" not in self_built
    assert "quest" not in lifecycle
    quest = non_routable["quest"]
    assert quest["status"] == "review"
    assert quest["allowed_host_exact"] == []
    assert quest["disposition"] == "device_platform_no_independent_web_service_proven"

    all_hosts = {
        host
        for service_id in ROUTABLE_IDS
        for host in services[service_id].get("allowed_host_exact", [])
    }
    assert not ({"amazonaws.com", "awsglobalaccelerator.com", "cloudfront.net", "threads.net"} & all_hosts)
