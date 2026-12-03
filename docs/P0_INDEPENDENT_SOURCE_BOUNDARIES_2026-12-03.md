# P0 Independent Official Source Boundaries — 2026-12-03

This change registers three independent official discovery inputs. It does **not** promote any service beyond lifecycle `review`, and it does not add any service to the Durable Bridge default processing batch.

## Lifecycle and evidence contract

- `config/source_canary_state.yaml` remains the lifecycle source of truth. All three services start at `review` with discovery enabled; this is not a production eligibility claim.
- Each official page is bound explicitly through `source_bindings` to the existing `official_web` adapter.
- The Source generator records the resolved URL, retrieval timestamp, response SHA-256, parser version, authority, service ID and per-domain evidence linkage in the snapshot manifest and provenance.
- Exact host allowlists are used. No broad suffix, vendor, CDN, ASN or cloud-provider ownership inference is permitted.
- After merge, the Source Durable Bridge should be driven by the service-definition diff and the selective planner added in PR #204. It must execute only `bitbucket,npm,pypi`; no default batch expansion is intended.
- Any missing/empty official extraction, fetch failure, schema error or cross-service conflict remains fail-closed. Candidate or durable artifacts do not change lifecycle state; Collection provenance, Phase-2, Canary and Production gates remain separate.

## Bitbucket Cloud

**Included exact hosts**

| Host | Role | Official evidence |
|---|---|---|
| `bitbucket.org` | Product website, HTTPS clone and OAuth authorization/token endpoints | [Bitbucket Cloud REST API](https://developer.atlassian.com/cloud/bitbucket/rest/) |
| `api.bitbucket.org` | REST API endpoint for OAuth 2.0 authenticated API requests | [Bitbucket Cloud REST API](https://developer.atlassian.com/cloud/bitbucket/rest/) |
| `ssh.bitbucket.org` | Current SSH endpoint | [Bitbucket Cloud changelog](https://developer.atlassian.com/cloud/bitbucket/changelog/) |
| `altssh.bitbucket.org` | Alternate SSH endpoint over port 443 | [Bitbucket Cloud firewall allowlist](https://support.atlassian.com/bitbucket-cloud/docs/what-are-the-bitbucket-cloud-ip-addresses-i-should-use-to-configure-my-corporate-firewall/) |

The changelog records the 2026-10-28 deprecation of SSH access through `bitbucket.org` in favor of `ssh.bitbucket.org`. The official firewall document groups the four exact Bitbucket hosts in its host allowlist. It also documents CloudFront static content delivery; CloudFront is shared infrastructure and is **not** included in this service boundary.

For Source's automated evidence capture, the API host is bound to Atlassian Support's [Using API tokens](https://support.atlassian.com/bitbucket-cloud/docs/using-api-tokens/) documentation, which provides canonical requests to `https://api.bitbucket.org/2.0`. The detailed [REST API reference](https://developer.atlassian.com/cloud/bitbucket/rest/) remains a curated role/reference citation, but its full HTML capture currently fails in the existing extractor with `Invalid IPv6 URL`; it is therefore not used as an automated extraction input. This is a parser-compatibility exclusion, not a relaxation of the exact host boundary.

Excluded: `*.atlassian.com`, `*.cloudfront.net`, other Atlassian products and any IP/ASN range not explicitly bound to Bitbucket.

## npm

**Included exact hosts**

| Host | Role | Official evidence |
|---|---|---|
| `npmjs.com`, `www.npmjs.com` | npm website | [About npm](https://docs.npmjs.com/about-npm/) |
| `registry.npmjs.org` | Default public package registry | [npm Registry documentation](https://docs.npmjs.com/using-npm/registry.html/) |

npm's official documentation distinguishes the website, CLI and registry as three components. The CLI is a client, not a separate service host. The public registry default is `https://registry.npmjs.org`.

Excluded: `docs.npmjs.com` as documentation-only evidence, third-party mirrors, guessed API endpoints and any CDN or hosting-provider domains.

## PyPI

**Included exact hosts**

| Host | Role | Official evidence |
|---|---|---|
| `pypi.org` | PyPI package index and product site | [PyPI Index API](https://docs.pypi.org/api/index-api/) |
| `docs.pypi.org` | PyPI user documentation | [PyPI API documentation](https://docs.pypi.org/api/) |
| `files.pythonhosted.org` | Package distribution file downloads | [PyPI API docs](https://docs.pypi.org/api/) · [Index API examples](https://docs.pypi.org/api/index-api/) · [official file-hosting incident report](https://blog.pypi.org/posts/2026-09-08-file-hosting-errors/) |

PyPI's API documentation uses `files.pythonhosted.org` in canonical distribution URLs. The official September 2026 incident report describes it as PyPI's file-hosting frontend, backed by Fastly with B2/S3 origins. Those delivery/storage providers are infrastructure, not additional PyPI service hosts.

The October 2026 documentation-move notice distinguishes the user documentation on `docs.pypi.org` from Warehouse developer documentation on `dev.pypi.org`. The latter is excluded from this user-facing package service boundary.

Excluded: `dev.pypi.org`, `blog.pypi.org`, the broad `pythonhosted.org` suffix, Fastly, Backblaze, Amazon S3 and other storage/CDN/provider hosts.

## Explicit non-goals

- No source lifecycle promotion to `verified`, `canary` or `production`.
- No addition to `default_processing_batch`.
- No Collection immutable binding or LKG modification.
- No blanket wildcard expansion from any apex host.
- No inferred shared infrastructure, CDN, ASN, IP or vendor ownership.
