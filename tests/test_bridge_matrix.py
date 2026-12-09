from __future__ import annotations

import pytest

from source_engine.bridge_matrix import (
    ZERO_SHA,
    changed_service_ids,
    parse_wave_services,
    resolve_service_matrix,
)


DEFAULT_BATCH = ["existing-a", "existing-b"]
BEFORE_SHA = "1" * 40


def test_changed_service_ids_selects_added_and_modified_in_current_order() -> None:
    previous = {
        "unchanged": {"exact": ["old.example"]},
        "modified": {"exact": ["before.example"]},
        "removed": {"exact": ["removed.example"]},
    }
    current = {
        "unchanged": {"exact": ["old.example"]},
        "new-service": {"exact": ["new.example"]},
        "modified": {"exact": ["after.example"]},
    }

    assert changed_service_ids(previous, current) == ["new-service", "modified"]


def test_changed_service_ids_returns_empty_for_identical_mappings() -> None:
    services = {"stable": {"exact": ["stable.example"]}}

    assert changed_service_ids(services, dict(services)) == []


def test_removed_only_wave_change_fails_closed() -> None:
    with pytest.raises(ValueError, match="refusing to fall back"):
        changed_service_ids({"removed": {"exact": ["removed.example"]}}, {})


def test_push_uses_only_changed_p1_p2_services() -> None:
    previous = {
        "unchanged": {"exact": ["unchanged.example"]},
        "huawei-iam-api": {"exact": ["iam.example"]},
        "huawei-ecs-api": {"exact": ["ecs-old.example"]},
    }
    current = {
        "unchanged": {"exact": ["unchanged.example"]},
        "huawei-iam-api": {"exact": ["iam.example"]},
        "huawei-ecs-api": {"exact": ["ecs-new.example"]},
        "huawei-obs-api": {"exact": ["obs.example"]},
    }

    services, mode = resolve_service_matrix(
        services_input="",
        event_name="push",
        before_sha=BEFORE_SHA,
        previous_services=previous,
        current_services=current,
        default_batch=DEFAULT_BATCH,
    )

    assert services == ["huawei-ecs-api", "huawei-obs-api"]
    assert mode == "push_changed_p1_p2_services"


def test_manual_selective_input_is_deduplicated_and_preserves_order() -> None:
    services, mode = resolve_service_matrix(
        services_input="huawei-iam-api, huawei-ecs-api;huawei-iam-api",
        event_name="workflow_dispatch",
        before_sha="",
        previous_services=None,
        current_services={},
        default_batch=DEFAULT_BATCH,
        current_service_definitions={
            "huawei-iam-api": {},
            "huawei-ecs-api": {},
            "existing-a": {},
            "existing-b": {},
        },
    )

    assert services == ["huawei-iam-api", "huawei-ecs-api"]
    assert mode == "selective"


def test_manual_selective_input_rejects_unknown_service_ids() -> None:
    with pytest.raises(ValueError, match="unknown service ids"):
        resolve_service_matrix(
            services_input="known-service,unknown-service",
            event_name="workflow_dispatch",
            before_sha="",
            previous_services=None,
            current_services={},
            default_batch=DEFAULT_BATCH,
            current_service_definitions={
                **{service_id: {} for service_id in DEFAULT_BATCH},
                "known-service": {},
            },
        )


def test_manual_selective_input_requires_service_catalog_for_allowlist_validation() -> None:
    with pytest.raises(ValueError, match="requires config/services.yaml"):
        resolve_service_matrix(
            services_input="known-service",
            event_name="workflow_dispatch",
            before_sha="",
            previous_services=None,
            current_services={},
            default_batch=DEFAULT_BATCH,
        )


def test_default_batch_rejects_unknown_service_ids_when_catalog_is_available() -> None:
    with pytest.raises(ValueError, match="default_processing_batch contains unknown service ids"):
        resolve_service_matrix(
            services_input="",
            event_name="workflow_dispatch",
            before_sha="",
            previous_services=None,
            current_services={},
            default_batch=["known-service", "unknown-service"],
            current_service_definitions={"known-service": {}},
        )


@pytest.mark.parametrize("value", ["", "default", "batch", "all-batch", "all"])
def test_default_mode_keeps_existing_default_batch(value: str) -> None:
    services, mode = resolve_service_matrix(
        services_input=value,
        event_name="workflow_dispatch",
        before_sha="",
        previous_services=None,
        current_services={},
        default_batch=DEFAULT_BATCH,
    )

    assert services == DEFAULT_BATCH
    assert mode == "default_processing_batch"



def test_push_selects_only_changed_service_definitions() -> None:
    stable_wave = {"existing": {"exact": ["stable.example"]}}
    previous_registry = {
        **{service_id: {"official_sources": []} for service_id in DEFAULT_BATCH},
        "unchanged": {"official_sources": ["https://unchanged.example/"]},
        "modified": {"official_sources": ["https://before.example/"]},
    }
    current_registry = {
        **{service_id: {"official_sources": []} for service_id in DEFAULT_BATCH},
        "unchanged": {"official_sources": ["https://unchanged.example/"]},
        "modified": {"official_sources": ["https://after.example/"]},
        "bitbucket": {"official_sources": ["https://bitbucket.org/"]},
    }

    services, mode = resolve_service_matrix(
        services_input="",
        event_name="push",
        before_sha=BEFORE_SHA,
        previous_services=stable_wave,
        current_services=stable_wave,
        default_batch=DEFAULT_BATCH,
        changed_paths=["config/services.yaml"],
        previous_service_definitions=previous_registry,
        current_service_definitions=current_registry,
    )

    assert services == ["modified", "bitbucket"]
    assert mode == "push_changed_service_config"


def test_push_selects_service_from_self_built_asset_path() -> None:
    stable_wave = {"existing": {"exact": ["stable.example"]}}
    current_registry = {"npm": {"official_sources": ["https://www.npmjs.com/"]}}

    services, mode = resolve_service_matrix(
        services_input="",
        event_name="push",
        before_sha=BEFORE_SHA,
        previous_services=stable_wave,
        current_services=stable_wave,
        default_batch=DEFAULT_BATCH,
        changed_paths=["self_built/npm/domains.list"],
        current_service_definitions={
            **{service_id: {} for service_id in DEFAULT_BATCH},
            "existing": {},
            **current_registry,
        },
    )

    assert services == ["npm"]
    assert mode == "push_changed_service_config"


def test_push_global_adapter_change_fails_closed_instead_of_running_default_batch() -> None:
    stable_wave = {"existing": {"exact": ["stable.example"]}}

    with pytest.raises(ValueError, match="global source adapter configuration changed"):
        resolve_service_matrix(
            services_input="",
            event_name="push",
            before_sha=BEFORE_SHA,
            previous_services=stable_wave,
            current_services=stable_wave,
            default_batch=DEFAULT_BATCH,
            changed_paths=["config/source_adapters.yaml"],
        )


def test_push_service_definition_removal_fails_closed() -> None:
    stable_wave = {"existing": {"exact": ["stable.example"]}}

    with pytest.raises(ValueError, match="removed service ids"):
        resolve_service_matrix(
            services_input="",
            event_name="push",
            before_sha=BEFORE_SHA,
            previous_services=stable_wave,
            current_services=stable_wave,
            default_batch=DEFAULT_BATCH,
            changed_paths=["config/services.yaml"],
            previous_service_definitions={"retiring": {"official_sources": []}},
            current_service_definitions={
                service_id: {} for service_id in DEFAULT_BATCH
            },
        )


def test_push_selected_wave_service_must_exist_in_service_catalog() -> None:
    stable = {"stable": {"exact": ["stable.example"]}}
    changed = {"new-wave-service": {"exact": ["new.example"]}}
    service_catalog = {service_id: {} for service_id in DEFAULT_BATCH}

    with pytest.raises(ValueError, match="push-selected-services contains unknown service ids"):
        resolve_service_matrix(
            services_input="",
            event_name="push",
            before_sha=BEFORE_SHA,
            previous_services=stable,
            current_services=changed,
            default_batch=DEFAULT_BATCH,
            current_service_definitions=service_catalog,
        )


def test_push_without_service_scoped_changes_fails_closed_instead_of_running_default_batch() -> None:
    stable = {"existing": {"exact": ["stable.example"]}}

    with pytest.raises(ValueError, match="no service-scoped P1/P2 or Source configuration change"):
        resolve_service_matrix(
            services_input="",
            event_name="push",
            before_sha=BEFORE_SHA,
            previous_services=stable,
            current_services=stable,
            default_batch=DEFAULT_BATCH,
            changed_paths=["generated/source/example/provenance.json", "snapshots/snap-example/manifest.json"],
        )


def test_push_without_previous_commit_fails_closed() -> None:
    with pytest.raises(ValueError, match="missing a valid before SHA"):
        resolve_service_matrix(
            services_input="",
            event_name="push",
            before_sha=ZERO_SHA,
            previous_services=None,
            current_services={"new": {"exact": ["new.example"]}},
            default_batch=DEFAULT_BATCH,
        )


def test_push_diff_requires_previous_configuration() -> None:
    with pytest.raises(ValueError, match="previous P1/P2 service mapping"):
        resolve_service_matrix(
            services_input="",
            event_name="push",
            before_sha=BEFORE_SHA,
            previous_services=None,
            current_services={},
            default_batch=DEFAULT_BATCH,
        )


def test_parse_wave_services_requires_services_mapping() -> None:
    parsed = parse_wave_services(
        "version: 1\nservices:\n  one: {exact: [one.example]}\n"
    )

    assert list(parsed) == ["one"]
    with pytest.raises(ValueError, match="services mapping"):
        parse_wave_services("version: 1\n")
