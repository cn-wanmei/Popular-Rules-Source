# Documentation index (Source)

## Start here
- [Root README](../README.md)
- [config/source_canary_state.yaml](../config/source_canary_state.yaml) — **lifecycle SSOT**
- [reports/generated/lifecycle.json](../reports/generated/lifecycle.json) — full per-service lifecycle (generated)
- [BLOCKED_BOARD.md](BLOCKED_BOARD.md) — blocked services board
- [FUNNEL_ACCELERATION.md](FUNNEL_ACCELERATION.md) — weekly canary quota + degraded repair

## Architecture
- [ARCHITECTURE.md](ARCHITECTURE.md)
- [SOURCE_COLLECTION_FUNNEL.md](SOURCE_COLLECTION_FUNNEL.md) — Source lifecycle ≠ Collection production
- [EVIDENCE_POLICY.md](EVIDENCE_POLICY.md)
- [DOMAIN_POLICY.md](DOMAIN_POLICY.md)
- [SERVICE_POLICY.md](SERVICE_POLICY.md)

## Operations / release
- [OPERATIONS.md](OPERATIONS.md)
- [RELEASE_POLICY.md](RELEASE_POLICY.md)
- [PROMOTION_CONTRACT.md](PROMOTION_CONTRACT.md)
- [CI_AUTOMATION.md](CI_AUTOMATION.md)
- [SECURITY.md](SECURITY.md)

## Engine
- `source_engine/` — generate / validate / release CLI (see root README)

## Related repos
- [Popular-Rules-Collection](https://github.com/cn-wanmei/Popular-Rules-Collection) — canonical identity & clients
- [Popular-Rules-Icon](https://github.com/cn-wanmei/Popular-Rules-Icon) — icon assets

## P2 service-tree discovery
- [P2 Payments boundaries](P2_PAYMENTS_BOUNDARIES_2026-12-14.md) — official sources and exact-host candidate boundaries

## Historical
- [archive/status/](archive/status/) — audit/phase notes

> Operational lifecycle is only authoritative in `config/source_canary_state.yaml`.
