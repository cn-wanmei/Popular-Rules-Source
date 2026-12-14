from __future__ import annotations

import yaml

from source_engine.extract import extract_domains_from_json
from source_engine.normalize import host_allowed


PAYMENT_BOUNDARIES = {
    "paypal": {
        "positive": {"www.paypal.com"},
        "negative": {"paypal.com", "api-m.paypal.com", "developer.paypal.com"},
    },
    "paypal-api": {
        "positive": {"api-m.paypal.com"},
        "negative": {"api-m.sandbox.paypal.com", "www.paypal.com", "developer.paypal.com"},
    },
    "xoom": {
        "positive": {"www.xoom.com"},
        "negative": {"xoom.com", "help.xoom.com", "www.paypal.com"},
    },
    "braintree": {
        "positive": {
            "api.braintreegateway.com",
            "www.braintreegateway.com",
            "gstatic.braintreegateway.com",
            "payments.braintree-api.com",
        },
        "negative": {
            "api.sandbox.braintreegateway.com",
            "www.sandbox.braintreegateway.com",
            "sandbox.braintreegateway.com",
            "www.paypal.com",
        },
    },
    "stripe-api": {
        "positive": {"api.stripe.com"},
        "negative": {"dashboard.stripe.com", "hooks.stripe.com", "www.paypal.com"},
    },
}


def _payment_services():
    with open("config/services.yaml", encoding="utf-8") as stream:
        return yaml.safe_load(stream)["services"]


def test_p2_payment_candidates_have_exact_host_allowlists():
    services = _payment_services()
    for service_id, boundary in PAYMENT_BOUNDARIES.items():
        config = services[service_id]
        exact = tuple(config.get("allowed_host_exact") or ())
        suffixes = tuple(config.get("allowed_host_suffixes") or ())

        assert set(exact) == boundary["positive"], service_id
        assert suffixes == (), service_id
        assert config["source_policy"]["official_required"] is True, service_id
        assert config["boundary"]["shared_infrastructure_allowed"] is False, service_id


def test_p2_payment_candidates_reject_parent_sibling_and_sandbox_hosts():
    services = _payment_services()
    for service_id, boundary in PAYMENT_BOUNDARIES.items():
        config = services[service_id]
        exact = tuple(config.get("allowed_host_exact") or ())
        suffixes = tuple(config.get("allowed_host_suffixes") or ())

        for host in boundary["positive"]:
            assert host_allowed(host, exact, suffixes), (service_id, host)
        for host in boundary["negative"]:
            assert not host_allowed(host, exact, suffixes), (service_id, host)


def test_p2_payment_services_remain_review_only():
    with open("config/source_canary_state.yaml", encoding="utf-8") as stream:
        lifecycle = yaml.safe_load(stream)["services"]

    for service_id in PAYMENT_BOUNDARIES:
        assert lifecycle[service_id]["state"] == "review"
        assert lifecycle[service_id]["enabled"] is True


PAYPAL_API_DOCS_URL = "https://developer.paypal.com/api/rest/requests/"
PAYPAL_API_OPENAPI_URL = "https://raw.githubusercontent.com/paypal/paypal-rest-api-specifications/1d6f9b9ef2c04cac3e06762addbcb02c5cf93a01/openapi/payments_payment_v2.json"


def test_paypal_api_uses_pinned_official_openapi_input():
    config = _payment_services()["paypal-api"]

    assert PAYPAL_API_DOCS_URL in config["official_sources"]
    assert PAYPAL_API_OPENAPI_URL in config["official_sources"]
    assert config["source_bindings"] == [
        {"url": PAYPAL_API_OPENAPI_URL, "adapter": "official_web"}
    ]


def test_paypal_api_json_extraction_keeps_live_server_and_rejects_sandbox():
    import json

    payload = {
        "servers": [
            {"url": "https://api-m.paypal.com"},
            {"url": "https://api-m.sandbox.paypal.com"},
        ]
    }
    found = extract_domains_from_json(
        json.dumps(payload).encode("utf-8"),
        ("api-m.paypal.com",),
        (),
    )

    assert found == ["api-m.paypal.com"]
