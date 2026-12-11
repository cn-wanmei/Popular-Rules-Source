from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SERVICE_IDS = {
    "primevideo", "twitch", "kindle", "amazonpay", "imdb",
    "facebook", "instagram", "whatsapp", "threads", "meta-ai", "horizon", "quest",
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


def test_p2_amazon_meta_service_tree_uses_exact_official_hosts_and_review_lifecycle():
    services = _yaml(ROOT / "config/services.yaml")["services"]
    self_built = _yaml(ROOT / "config/self_built_services.yaml")["services"]
    lifecycle = _yaml(ROOT / "config/source_canary_state.yaml")["services"]

    assert SERVICE_IDS <= set(services)
    assert SERVICE_IDS <= set(self_built)
    assert SERVICE_IDS <= set(lifecycle)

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

    quest = services["quest"]
    assert quest["allowed_host_exact"] == []
    assert quest.get("allowed_host_suffixes", []) == []
    assert quest["candidate_disposition"] == "device_platform_no_independent_web_service_proven"
    assert self_built["quest"]["candidate_disposition"] == quest["candidate_disposition"]
    assert lifecycle["quest"]["state"] == "review"

    all_hosts = {
        host
        for service_id in SERVICE_IDS
        for host in services[service_id].get("allowed_host_exact", [])
    }
    assert not ({"amazonaws.com", "awsglobalaccelerator.com", "cloudfront.net", "threads.net"} & all_hosts)
