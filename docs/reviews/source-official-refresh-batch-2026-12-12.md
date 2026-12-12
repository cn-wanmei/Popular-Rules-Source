# Official Source snapshot refresh batch review — 2026-12-12

## Scope and provenance

This is the owner-authored review handoff for the scheduled official-source generation run `49000666834` (2026-12-12 16:56:58–17:01:45 UTC). The job completed successfully; both `python -m source_engine validate` and `python -m source_engine generate --all --allow-blocked` passed. Its generated refresh branch is `automation/source-refresh-49000666834`, head `a8f2d0d188925195cdaade7e8b14e6f2e04b74a6`, based on Source main `c969b8fe6f52ebf638c89477ef673a23e3cbde19`.

The scheduled workflow successfully uploaded its handoff evidence and opened Bot PR #231. That PR's Actions CI ended `action_required` without a job, so it is not treated as full CI evidence. This owner-authored review PR is created from the exact same generated commit plus this audit record so the normal pull-request CI can run.

## Batch inventory

The refresh contains 25 service snapshots, each with an immutable directory containing `manifest.json`, `provenance.json`, `domains.txt`, `snapshot_content.json`, and `checksums.json`, plus the generated Source projection. The services and snapshot IDs are:

| Service | Snapshot ID | State |
|---|---|---|
| 1688 | `snap-1688-02ead7ebeac175f9338b4ae9` | CANDIDATE |
| Amazon Pay | `snap-amazonpay-7c7d4b2ef4deb333cea191a1` | CANDIDATE |
| Baidu Netdisk | `snap-baidunetdisk-19e79b7e21c5c316d7be26de` | CANDIDATE |
| Bitbucket | `snap-bitbucket-a00022b965728ce520e13ce8` | CANDIDATE |
| Cainiao | `snap-cainiao-4a9d73280bfb7c2586d14458` | CANDIDATE |
| Doubao | `snap-doubao-1e0e4e148054117123cc172a` | CANDIDATE |
| Facebook | `snap-facebook-91959c3f96500dea1d84114c` | CANDIDATE |
| Firebase | `snap-firebase-73f26c2bb72204936918b55c` | CANDIDATE |
| Google Cloud | `snap-googlecloud-7d29bd6ca83fb6878b01a90a` | CANDIDATE |
| Horizon | `snap-horizon-3b814c9fe070776fa4c50a43` | CANDIDATE |
| IMDb | `snap-imdb-005fdf74f7a42c86459f0056` | CANDIDATE |
| Instagram | `snap-instagram-ad4dce9fc14dfc3b136ce56f` | CANDIDATE |
| Kindle | `snap-kindle-b18910c25b8bb9af9d1974de` | CANDIDATE |
| Meta AI | `snap-meta-ai-fe8b8293a17063ff3e62da35` | CANDIDATE |
| npm | `snap-npm-a940448982b07e7b9a3e9ef3` | CANDIDATE |
| Prime Video | `snap-primevideo-4b11d15a368981b84595703a` | CANDIDATE |
| PyPI | `snap-pypi-768b49f3e45521571a9e0a4b` | CANDIDATE |
| Taobao | `snap-taobao-1d6beee81d67c36874b597d5` | REVIEW |
| Tencent Cloud | `snap-tencentcloud-7f35f28246e08efff773fc55` | CANDIDATE |
| Tencent Meeting | `snap-tencentmeeting-ab1b13f83897ee3aaa97f1cc` | CANDIDATE |
| Threads | `snap-threads-a9bca76ee03bb2dddaa8d31b` | CANDIDATE |
| Tmall | `snap-tmall-3b1eb5e42f728d9417f88bb8` | CANDIDATE |
| Twitch | `snap-twitch-16c26b60e6393f9efcece689` | CANDIDATE |
| WeCom | `snap-wecom-25ff3e0ef362d4342875172c` | CANDIDATE |
| WhatsApp | `snap-whatsapp-41fa39f9703af029f5b2746a` | CANDIDATE |

## Evidence and candidate quality review

A manifest-level inspection of all 25 entries found:
- 25/25 manifests declare at least one official source and contain `errors=[]`.
- 25/25 have `unverified_candidate_count=0`.
- 24 snapshots remain `CANDIDATE`; Taobao remains `REVIEW`.
- All 25 snapshots have a checksums file, with no release-state or lifecycle promotion implied by this refresh.

Most services have no domain additions or removals relative to their latest eligible immutable candidate snapshot. Two deliberate review notes are preserved below.

### Taobao — mandatory REVIEW hold

Snapshot `snap-taobao-1d6beee81d67c36874b597d5` contains only `open.taobao.com`, compared with 14 domains in the previous eligible snapshot. Thirteen domains are removed (92.857% removal ratio); the manifest correctly sets `change_assessment.status=REVIEW_REMOVAL` and `release_state=REVIEW`. This must remain REVIEW until a separate human review of the removals is recorded. Do not promote Taobao or replace any Collection production/LKG pointer as a side effect of this batch.

### Bitbucket — new evidence identity; lifecycle decision deferred

The refreshed Bitbucket snapshot is `snap-bitbucket-a00022b965728ce520e13ce8`. It retains the exact four-host set:
`altssh.bitbucket.org`, `api.bitbucket.org`, `bitbucket.org`, and `ssh.bitbucket.org`.
It has four official sources and ten extracted host references, with no extraction errors and zero unverified candidates. The snapshot identity differs from both earlier refresh batches. Any Bitbucket lifecycle transition must therefore wait until this exact snapshot is persisted by the Durable Bridge and its Release/provenance digests are re-verified. The superseded lifecycle draft must not be reused.

### Tencent Cloud — candidate baseline is consistent

Snapshot `snap-tencentcloud-7f35f28246e08efff773fc55` contains `buy.cloud.tencent.com`, `cloud.tencent.com`, and `market.cloud.tencent.com`. Its previous-count and empty domain-diff are consistent with the most recent eligible immutable candidate baseline, which already contains the same three domains. This is not an unreviewed expansion. The generated projection is refreshed to that candidate set; the service remains CANDIDATE.

## Supersession

This 25-service batch supersedes the older owner-reviewed 13-service PR #230 and the bot-created scheduled PR #231. The older PRs should be closed without merge after this owner-authored PR is opened. Their immutable snapshot directories remain on their respective branches only; no old batch is to be merged separately.

## Merge and downstream gates

1. The full Source pull-request CI for this owner-authored PR must pass, including pytest, all-service generation, candidate audit, schema validation, conflict check, total audit, qualification report, and Collection registration reconciliation.
2. Keep Taobao at REVIEW. Keep all other services at their present lifecycle state; these snapshots alone do not authorize Canary or Production.
3. Merge only after full CI passes and snapshot manifests, provenance, generated projections and checksums remain consistent.
4. After merge, allow the Source main push to trigger Durable Source Bridge. Verify every service has a durable Release, with exact immutable Snapshot ID and Release digest, complete run/seal status, no missing snapshots, and no mismatches.
5. Only after the new Bitbucket snapshot is durably sealed, reopen a separate evidence-based Bitbucket lifecycle review against its exact new persistence commit.
6. Collection handoff/materialization is a separate downstream gate. Do not modify production rule bindings, Last Known Good, production activation, or rollback pointers as part of this Source snapshot refresh.
