from __future__ import annotations

import json
import os
import re
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import yaml


WAVE_CONFIG = Path("config/p1_p2_self_built_official_wave.yaml")
POLICY_CONFIG = Path("config/durable_release_policy.yaml")
SERVICE_CONFIG = Path("config/services.yaml")
SELF_BUILT_CONFIG = Path("config/self_built_services.yaml")
ADAPTERS_CONFIG = Path("config/source_adapters.yaml")
ZERO_SHA = "0" * 40
DEFAULT_ALIASES = {"default", "batch", "all-batch", "all"}


def _deduplicate(values: Sequence[str]) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()
    for value in values:
        service_id = str(value).strip()
        if service_id and service_id not in seen:
            seen.add(service_id)
            ordered.append(service_id)
    return ordered


def _validate_service_ids(
    service_ids: Sequence[str],
    service_definitions: Mapping[str, Any] | None,
    *,
    source: str,
) -> None:
    """Fail closed when a requested batch references unknown service IDs."""
    if service_definitions is None:
        raise ValueError(
            f"{source} requires config/services.yaml for service allowlist validation"
        )
    unknown = sorted(set(service_ids) - set(service_definitions))
    if unknown:
        raise ValueError(f"{source} contains unknown service ids: {unknown}")


def parse_wave_services(document_text: str, *, source: str = "P1/P2 wave") -> dict[str, Any]:
    document = yaml.safe_load(document_text) or {}
    services = document.get("services") if isinstance(document, dict) else None
    if not isinstance(services, dict):
        raise ValueError(f"{source} must contain a services mapping")
    return {str(service_id): value for service_id, value in services.items()}


def _changed_mapping_ids(
    previous_services: Mapping[str, Any],
    current_services: Mapping[str, Any],
    *,
    source: str,
    reject_removals: bool = False,
) -> list[str]:
    """Return changed service IDs that still exist in the current P1/P2 wave.

    The current wave's insertion order is retained for deterministic matrix output.
    Removed-only changes fail closed rather than silently falling back to the
    default processing batch.
    """
    sentinel = object()
    changed = {
        service_id
        for service_id in set(previous_services) | set(current_services)
        if previous_services.get(service_id, sentinel) != current_services.get(service_id, sentinel)
    }
    removed = sorted(set(previous_services) - set(current_services))
    if reject_removals and removed:
        raise ValueError(
            f"{source} removed service ids {removed}; refusing automatic release planning"
        )
    selected = [service_id for service_id in current_services if service_id in changed]
    if changed and not selected:
        raise ValueError(
            f"{source} changed, but no changed service remains in the current mapping; "
            "refusing to fall back to the default processing batch"
        )
    return selected


def changed_service_ids(
    previous_services: Mapping[str, Any],
    current_services: Mapping[str, Any],
) -> list[str]:
    """Return changed P1/P2 services, preserving current wave order."""
    return _changed_mapping_ids(
        previous_services, current_services, source="P1/P2 wave"
    )


def changed_service_config_ids(
    *,
    changed_paths: Sequence[str],
    previous_service_definitions: Mapping[str, Any] | None,
    current_service_definitions: Mapping[str, Any] | None,
    previous_self_built_services: Mapping[str, Any] | None,
    current_self_built_services: Mapping[str, Any] | None,
) -> list[str]:
    """Map service-scoped Source config/assets changes to a selective matrix.

    Global adapter changes cannot be assigned safely to a subset of services;
    they fail closed and require an explicit workflow_dispatch decision.
    """
    paths = set(changed_paths)
    selected: list[str] = []

    if ADAPTERS_CONFIG.as_posix() in paths:
        raise ValueError(
            "global source adapter configuration changed; refusing the default "
            "processing batch because affected services cannot be inferred safely"
        )

    if SERVICE_CONFIG.as_posix() in paths:
        if previous_service_definitions is None or current_service_definitions is None:
            raise ValueError("service definitions are required for services.yaml push-diff planning")
        changed = _changed_mapping_ids(
            previous_service_definitions,
            current_service_definitions,
            source="config/services.yaml",
            reject_removals=True,
        )
        if not changed:
            raise ValueError(
                "config/services.yaml changed without a service-id change; "
                "refusing to fall back to the default processing batch"
            )
        selected.extend(changed)

    if SELF_BUILT_CONFIG.as_posix() in paths:
        if previous_self_built_services is None or current_self_built_services is None:
            raise ValueError("self-built service mappings are required for self_built_services.yaml push-diff planning")
        changed = _changed_mapping_ids(
            previous_self_built_services,
            current_self_built_services,
            source="config/self_built_services.yaml",
            reject_removals=True,
        )
        if not changed:
            raise ValueError(
                "config/self_built_services.yaml changed without a service-id change; "
                "refusing to fall back to the default processing batch"
            )
        selected.extend(changed)

    for raw_path in changed_paths:
        parts = Path(raw_path).parts
        if len(parts) >= 2 and parts[0] == "self_built":
            service_id = parts[1]
            if current_service_definitions is None or service_id not in current_service_definitions:
                raise ValueError(
                    f"self-built asset changed for unknown service {service_id!r}; "
                    "refusing automatic release planning"
                )
            selected.append(service_id)

    return _deduplicate(selected)


def resolve_service_matrix(
    *,
    services_input: str,
    event_name: str,
    before_sha: str,
    previous_services: Mapping[str, Any] | None,
    current_services: Mapping[str, Any],
    default_batch: Sequence[str],
    changed_paths: Sequence[str] = (),
    previous_service_definitions: Mapping[str, Any] | None = None,
    current_service_definitions: Mapping[str, Any] | None = None,
    previous_self_built_services: Mapping[str, Any] | None = None,
    current_self_built_services: Mapping[str, Any] | None = None,
) -> tuple[list[str], str]:
    default_services = _deduplicate(default_batch)
    if not default_services:
        raise ValueError("default_processing_batch missing or empty in durable_release_policy.yaml")
    if current_service_definitions is not None:
        _validate_service_ids(
            default_services,
            current_service_definitions,
            source="default_processing_batch",
        )

    raw = (services_input or "").strip()
    if raw:
        if raw.lower() in DEFAULT_ALIASES:
            return default_services, "default_processing_batch"
        explicit = _deduplicate(re.split(r"[,;\s]+", raw))
        if not explicit:
            raise ValueError("explicit services input produced an empty service matrix")
        _validate_service_ids(
            explicit,
            current_service_definitions,
            source="workflow_dispatch.services",
        )
        return explicit, "selective"

    if event_name == "push":
        if not before_sha or before_sha == ZERO_SHA:
            raise ValueError(
                "push event is missing a valid before SHA; refusing to fall back "
                "to the default processing batch"
            )
        if previous_services is None:
            raise ValueError("previous P1/P2 service mapping is required for push-diff planning")
        changed_wave = changed_service_ids(previous_services, current_services)
        changed_config = changed_service_config_ids(
            changed_paths=changed_paths,
            previous_service_definitions=previous_service_definitions,
            current_service_definitions=current_service_definitions,
            previous_self_built_services=previous_self_built_services,
            current_self_built_services=current_self_built_services,
        )
        selected = _deduplicate([*changed_wave, *changed_config])
        if selected and current_service_definitions is not None:
            _validate_service_ids(
                selected,
                current_service_definitions,
                source="push-selected-services",
            )
        if selected:
            if changed_wave and changed_config:
                return selected, "push_changed_p1_p2_and_service_config"
            if changed_config:
                return selected, "push_changed_service_config"
            return selected, "push_changed_p1_p2_services"
        raise ValueError(
            "push event contains no service-scoped P1/P2 or Source configuration change; "
            "refusing to fall back to the default processing batch"
        )

    if event_name == "workflow_dispatch":
        return default_services, "default_processing_batch"

    raise ValueError(f"unsupported Durable Source Bridge event: {event_name!r}")


def _load_yaml_mapping(path: Path, *, key: str | None = None) -> dict[str, Any]:
    if not path.is_file():
        raise ValueError(f"required configuration file is missing: {path}")
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    value = document.get(key) if key else document
    if not isinstance(value, dict):
        label = f" field {key!r}" if key else ""
        raise ValueError(f"configuration{label} in {path} must be a mapping")
    return value


def _load_previous_mapping(before_sha: str, path: Path) -> dict[str, Any]:
    result = subprocess.run(
        ["git", "show", f"{before_sha}:{path.as_posix()}"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"cannot read previous configuration {path.as_posix()} from push base "
            f"commit {before_sha}: {result.stderr.strip()}"
        )
    return parse_wave_services(result.stdout, source=f"{before_sha}:{path.as_posix()}")


def _load_previous_wave(before_sha: str) -> dict[str, Any]:
    return _load_previous_mapping(before_sha, WAVE_CONFIG)


def _changed_paths(before_sha: str) -> list[str]:
    result = subprocess.run(
        ["git", "diff", "--name-only", before_sha, "HEAD"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"cannot inspect changed paths between {before_sha} and HEAD: {result.stderr.strip()}"
        )
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def main() -> int:
    current_services = parse_wave_services(
        WAVE_CONFIG.read_text(encoding="utf-8"),
        source=str(WAVE_CONFIG),
    )
    policy = _load_yaml_mapping(POLICY_CONFIG)
    default_batch = policy.get("default_processing_batch")
    if not isinstance(default_batch, list):
        raise ValueError("default_processing_batch must be a list in durable_release_policy.yaml")

    event_name = os.environ.get("BRIDGE_EVENT_NAME", "")
    before_sha = os.environ.get("BRIDGE_EVENT_BEFORE", "")
    services_input = os.environ.get("SERVICES_INPUT", "")

    current_service_definitions = _load_yaml_mapping(SERVICE_CONFIG, key="services")
    current_self_built_services = _load_yaml_mapping(SELF_BUILT_CONFIG, key="services")

    previous_services: dict[str, Any] | None = None
    changed_paths: list[str] = []
    previous_service_definitions: dict[str, Any] | None = None
    previous_self_built_services: dict[str, Any] | None = None
    if event_name == "push" and before_sha and before_sha != ZERO_SHA and not services_input.strip():
        previous_services = _load_previous_wave(before_sha)
        changed_paths = _changed_paths(before_sha)
        if SERVICE_CONFIG.as_posix() in changed_paths:
            previous_service_definitions = _load_previous_mapping(before_sha, SERVICE_CONFIG)
        if SELF_BUILT_CONFIG.as_posix() in changed_paths:
            previous_self_built_services = _load_previous_mapping(before_sha, SELF_BUILT_CONFIG)

    services, mode = resolve_service_matrix(
        services_input=services_input,
        event_name=event_name,
        before_sha=before_sha,
        previous_services=previous_services,
        current_services=current_services,
        default_batch=default_batch,
        changed_paths=changed_paths,
        previous_service_definitions=previous_service_definitions,
        current_service_definitions=current_service_definitions,
        previous_self_built_services=previous_self_built_services,
        current_self_built_services=current_self_built_services,
    )

    matrix = {"service": services}
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        raise ValueError("GITHUB_OUTPUT is required when running inside GitHub Actions")
    with Path(output_path).open("a", encoding="utf-8") as output:
        output.write(f"matrix={json.dumps(matrix, separators=(',', ':'))}\n")
        output.write(f"service_count={len(services)}\n")
        output.write(f"planned_services={json.dumps(services, separators=(',', ':'))}\n")

    print(json.dumps({"mode": mode, "count": len(services), "services": services}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
