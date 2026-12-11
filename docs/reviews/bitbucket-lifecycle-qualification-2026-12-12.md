# Bitbucket Cloud lifecycle qualification — 2026-12-12

## Decision

Advance **Bitbucket Cloud** from lifecycle `review` to **`verified` only**.

This decision is service-specific and limited to Source evidence qualification. It is **not** Canary, Production, a Collection production binding, or permission to replace any Production pointer. `enabled` remains true and `production_activated` remains false.

## Exact immutable Source identity reviewed

- Source main reviewed: `c969b8fe6f52ebf638c89477ef673a23e3cbde19`
- Durable persistence ref: `8635e06c46e4358132ef6db53728299308278a96`
- Snapshot: `snap-bitbucket-f3d0b2749d0044a7e0f95111`
- Release state: `CANDIDATE`
- Handoff eligibility: `true`
- Release digest: `f3d0b2749d0044a7e0f95111412c38932da77a66a974d0b492d87212bfd35706`
- Content digest: `db6097fda1e8b288c4b2f252c9ce976f3bbeb05670c9c24514ea5ba35ab9676a`
- Evidence digest: `c1f1ec3a4293cab6887303fbabdbfb3fcd4ca7883a5cb1af08f8665feedfb7f7`
- Policy digest: `500c1ba72c1711df13a9d52b3a5860e82715ce19ecc2858ff36ba6be04054551`
- Generator digest: `4c34fc84ab11ab72d358576fa3fbb9157871c8d963c1a1a1d8839641adce003a`
- Release identity version: `2`
- Change assessment: `OK` (growth ratio 1.0; removal ratio 0.0)
- Validation errors: none
- Unverified candidates: 0
- Phase-2 at the exact Source ref: `verified=true`, `blockers=[]`, exact snapshot and release digest match, declared lifecycle before this decision `review`.

The immutable snapshot checksum manifest records:
- `domains.txt`: `47dbf7fae773497eeb51357b3ca32d64fc3fb880de7d43971cd1b23507c092ef`
- `manifest.json`: `413eca52de549101b792afce3ffacaab822ca52fcaf08b191bcbe5a382450fcd`
- `provenance.json`: `13b2f19866110523919b8f9648b8481c2ed346dc4517c7ac49791d3679ff91f7`
- `snapshot_content.json`: `e233e5f8f7f7b19281a7411cbebee364cadef7a8594759634b870ca1bb71c49f`

The Durable Bridge report at persistence ref `8635e06c46e4358132ef6db53728299308278a96` reports the Bitbucket service as `PERSISTED`; the sealed Phase-2 alignment reports 304 matched services and zero mismatches. The exact immutable Release and provenance agree on the snapshot ID and release digest. Source main reviewed for this refreshed decision is `c969b8fe6f52ebf638c89477ef673a23e3cbde19`; the review remains limited to this Bitbucket lifecycle transition.

## Exact host inventory and ownership boundary

The Source snapshot contains exactly these four hosts:

| Exact host | Evidence mapping | Qualification |
|---|---|---|
| `bitbucket.org` | EV-bitbucket-001, EV-bitbucket-002, EV-bitbucket-003, EV-bitbucket-004 | Official Bitbucket Cloud web surface; official documentation also uses this host for HTTPS clone and OAuth token endpoints. Retain as a service host. |
| `api.bitbucket.org` | EV-bitbucket-002, EV-bitbucket-003, EV-bitbucket-004 | Official REST API host. Atlassian's REST reference states OAuth 2.0 authenticated API requests are directed to this host. |
| `ssh.bitbucket.org` | EV-bitbucket-003, EV-bitbucket-004 | Preferred SSH hostname after Atlassian's 2026-10-28 deprecation notice for SSH via `bitbucket.org`. |
| `altssh.bitbucket.org` | EV-bitbucket-002, EV-bitbucket-004 | Alternate SSH hostname explicitly included in Atlassian's official allowlist documentation. |

No wildcard suffixes are configured. The host inventory is not expanded to all `atlassian.com` properties, all Atlassian products, third-party integrations, tenant hosts, or cloud/CDN infrastructure.

### Current official-source recheck — 2026-12-12

The following official documentation was re-opened for this qualification decision:

1. Bitbucket Cloud REST API: https://developer.atlassian.com/cloud/bitbucket/rest/
   - Describes the Bitbucket Cloud REST API and the `api.bitbucket.org` API request base.
   - Documents `bitbucket.org` for OAuth token and HTTPS clone examples.
2. Atlassian firewall allowlist: https://support.atlassian.com/bitbucket-cloud/docs/what-are-the-bitbucket-cloud-ip-addresses-i-should-use-to-configure-my-corporate-firewall/
   - Explicitly names `bitbucket.org`, `api.bitbucket.org`, `ssh.bitbucket.org`, and `altssh.bitbucket.org`.
3. Bitbucket Cloud changelog: https://developer.atlassian.com/cloud/bitbucket/changelog/
   - The current changelog page reports “Last updated Dec 10, 2026”.
   - Its 2026-10-28 notice deprecates SSH access via `bitbucket.org` in favor of `ssh.bitbucket.org`.

The snapshot's four official evidence records are all authority `official`, confidence `high`, status `verified`, strength `S3`, parser `domain-extractor-v4`; all have content hashes, evidence IDs and retrieval timestamps:

| Evidence ID | Source URL | Retrieved UTC | Content SHA-256 |
|---|---|---|---|
| EV-bitbucket-001-bb156fe7c51e | https://bitbucket.org/ | 2026-12-03 13:49:34 | `bb156fe7c51ec1f18adc5946d6bcbecbb95d0b0b18251739e805e48688cec912` |
| EV-bitbucket-002-f55b1b42db11 | https://support.atlassian.com/bitbucket-cloud/docs/using-api-tokens/ | 2026-12-03 13:49:34 | `f55b1b42db11c5182845322a3cb0cf892d2bc5e41a6d5adf8709481dcee25e5b` |
| EV-bitbucket-003-2cc29266db34 | https://developer.atlassian.com/cloud/bitbucket/changelog/ | 2026-12-03 13:49:34 | `2cc29266db3420b60349e40cf7a42d46c4b235573eaf2df071220fa94ff17801` |
| EV-bitbucket-004-1db9cd75b3d5 | https://support.atlassian.com/bitbucket-cloud/docs/what-are-the-bitbucket-cloud-ip-addresses-i-should-use-to-configure-my-corporate-firewall/ | 2026-12-03 13:49:34 | `1db9cd75b3d57fb6af5d0a6b032a5f062aa6cbf41e42d3b6e698f82a12048b42` |

### Explicit exclusions and limitations

- Atlassian documentation states Bitbucket Cloud uses Amazon CloudFront for static content. That is shared CDN infrastructure and does not justify adding `cloudfront.net` or assigning generic AWS/CloudFront tenant resources to Bitbucket.
- This qualification is a domain-scope decision only. IP and CIDR coverage remain `unknown` / `none`; the dynamic Atlassian IP-range feed is not copied into domain rules.
- The old `bitbucket.org` SSH endpoint is not treated as the preferred SSH route after the deprecation notice. The host remains valid for the documented Bitbucket web, HTTPS and OAuth uses.
- No customer-generated subdomain, tenant endpoint, wildcard, or unrelated Atlassian product domain is included.

## Lifecycle transition scope

This review supports only the transition:

`review` → `verified`

It does not authorize `canary`, `production`, or production activation. It does not create a Durable Release, change the Durable Bridge batch, or edit a Collection registry.

After this lifecycle change merges, the Source Lifecycle Status workflow must regenerate the lifecycle and Phase-2 read models and reseal the Durable Bridge report against the exact new persistence ref. The regenerated Bitbucket row must keep the same snapshot ID and release digest, report `verified=true`, no blockers, and `production_activated=false`.

Collection Handoff remains a separate downstream action. It must use the exact new Source persistence ref and pass the Collection identity, lifecycle, Phase-2, provenance and immutable binding checks. No existing Last Known Good binding may be replaced by this review document alone.


## Refreshed after Source main advancement

This review branch is based on Source main `c969b8fe6f52ebf638c89477ef673a23e3cbde19`. The Durable Bridge persistence seal remains at `8635e06c46e4358132ef6db53728299308278a96`; its Bitbucket row retains the same immutable snapshot ID and release digest, and exact-ref Phase-2 verification remains true with no blockers. The Source Lifecycle Status workflow must still regenerate and reseal the read models after this lifecycle decision merges.
