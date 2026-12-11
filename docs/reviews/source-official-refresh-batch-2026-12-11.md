# Official Source snapshot refresh batch review — 2026-12-12

## Scope

Review of the 13-service official-source refresh initially generated on 2026-12-11.

The candidate batch contains:
`1688`, `baidunetdisk`, `bitbucket`, `cainiao`, `doubao`, `firebase`, `googlecloud`, `pypi`, `taobao`, `tencentcloud`, `tencentmeeting`, `tmall`, and `wecom`.

The reviewed refresh commit is `d1b9891a8f2c9271a35ff6addcda387e8ed85cf6`. It was generated against Source base `1f93f88d390785a8d9a5254e54297954e81ba736`; current Source main at review time is `c969b8fe6f52ebf638c89477ef673a23e3cbde19`. CI for the original bot-created PR was reported as `action_required` with no jobs, so this record does not treat that run as a test pass.

## Candidate and review summary

For all 13 refreshed snapshots, the manifest records official authority evidence, `errors=[]`, and `unverified_candidate_count=0`.

- Twelve services remain `CANDIDATE`: 1688, baidunetdisk, bitbucket, cainiao, doubao, firebase, googlecloud, pypi, tencentcloud, tencentmeeting, tmall, and wecom.
- Taobao remains `REVIEW`. Its refreshed snapshot contains only `open.taobao.com`, down from 14 previously materialized hosts. Thirteen removals are recorded and `change_assessment.status=REVIEW_REMOVAL` with a 0.928571 removal ratio. This is an intentional hold for explicit human review; it must not advance lifecycle state or replace any Collection binding or Last Known Good pointer as a side effect of this refresh.

## Tencent Cloud baseline and materialized projection

The refreshed Tencent Cloud snapshot `snap-tencentcloud-261899f02aa48865d233e50d` contains:
- `buy.cloud.tencent.com`
- `cloud.tencent.com`
- `market.cloud.tencent.com`

The generator's `latest_domains(service_id)` function selects the newest `source_snapshot_v2` manifest in state `CANDIDATE` or `PUBLISHED`, then computes the delta from that snapshot. On the current Source main, the latest existing eligible Tencent Cloud snapshot is `snap-tencentcloud-2df2cceefa7b73f4f4eaf467`, created 2026-12-09, and it already contains the same three domains. An earlier 2026-12-07 snapshot `snap-tencentcloud-a9a1e30812a66fea813fe0b1` also contains the same three domains. Therefore the refreshed snapshot's `previous_domain_count=3` and empty `domain_diff` are consistent with the actual latest-candidate baseline; this is not a new-domain addition.

There is a separate materialized projection lag: current main's `generated/source/tencentcloud/domains.txt` still contains only `cloud.tencent.com`, while the latest eligible immutable candidate contains all three hosts. The refresh updates the generated projection to match the latest immutable candidate. The refreshed Tencent Cloud manifest has official authority evidence, `errors=[]`, zero unverified candidates, and release state `CANDIDATE`.

This finding is recorded as projection reconciliation, not a blocking domain-diff error. It does not authorize promotion to Canary or Production.
 
## Bitbucket dependency

The refreshed Bitbucket snapshot is `snap-bitbucket-75303c128c947a7942cf044b`, with release digest `75303c128c947a7942cf044baa2bfbc48001887a2f39e6d213dcadc8a859cb18`. It retains exactly the same four hosts as the prior snapshot, with no domain additions/removals, but has refreshed official evidence and a new immutable identity. Any Bitbucket lifecycle qualification must be based on this refreshed snapshot and its exact persisted Source ref, not the superseded snapshot `snap-bitbucket-f3d0b2749d0044a7e0f95111`.

## Merge constraints

1. Obtain real CI results on the human-created review PR; the original `action_required` run is not evidence of success.
2. Resolve the Tencent Cloud previous-domain baseline discrepancy before merging this batch.
3. Keep Taobao in `REVIEW`; do not auto-promote it.
4. Keep all other refreshed services at their existing lifecycle stages; this refresh alone does not authorize Canary or Production.
5. Do not change Collection production bindings, Last Known Good pointers, or Production/rollback pointers as part of this refresh.
6. After a corrected refresh merges, persist the exact new Source snapshots through Durable Bridge and regenerate the Source lifecycle/Phase-2 seal before downstream Collection handoff.
