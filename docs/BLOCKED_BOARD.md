# Source 阻塞看板（自动生成）

> generated_at: `2026-12-11T21:02:59Z`

权威：`config/source_canary_state.yaml` + `reports/generated/lifecycle.json`。

## BLOCKED

| Service | Lifecycle | Release | Domains |
|---|---|---|---:|
| — | — | — | — |

## domains = 0

| Service | Lifecycle | Release | Domains |
|---|---|---|---:|
| amazonpay | REVIEW | NO_SNAPSHOT | 0 |
| facebook | REVIEW | NO_SNAPSHOT | 0 |
| horizon | REVIEW | NO_SNAPSHOT | 0 |
| imdb | REVIEW | NO_SNAPSHOT | 0 |
| instagram | REVIEW | NO_SNAPSHOT | 0 |
| kindle | REVIEW | NO_SNAPSHOT | 0 |
| meta-ai | REVIEW | NO_SNAPSHOT | 0 |
| primevideo | REVIEW | NO_SNAPSHOT | 0 |
| threads | REVIEW | NO_SNAPSHOT | 0 |
| twitch | REVIEW | NO_SNAPSHOT | 0 |
| whatsapp | REVIEW | NO_SNAPSHOT | 0 |

## 处理原则

1. 禁止用空结果覆盖 Last Known Good。
2. BLOCKED / domains=0 必须先修 adapter 或明确策略，再谈晋升。
3. Collection Source health 与本表交叉核对。
