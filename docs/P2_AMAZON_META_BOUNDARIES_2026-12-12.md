# P2 Amazon / Meta Service-Tree Boundary Candidates — 2026-12-12

This is a **candidate registration**, not a verification or Production promotion. The eleven independently routable candidates registered as Source services remain at lifecycle `review`. The Source generator must fetch each official input, record its response SHA-256 and retrieval timestamp, and produce a service-scoped immutable candidate snapshot before any later qualification.

## Boundary matrix

| Service | Official evidence inputs | Exact candidate host boundary | Disposition |
|---|---|---|---|
| Prime Video | https://www.primevideo.com/ ; https://www.primevideo.com/help/ | `www.primevideo.com` | Distinct streaming surface; Amazon retail/account hosts excluded. |
| Twitch | https://www.twitch.tv/p/en/about/ ; https://www.twitch.tv/p/en/terms-of-service/ ; https://help.twitch.tv/s/article/how-twitch-contacts-you?language=en_US | `twitch.tv`, `www.twitch.tv`, `auth.twitch.tv`, `dashboard.twitch.tv`, `help.twitch.tv`, `appeals.twitch.tv` | Use only exact Twitch hosts explicitly documented by Twitch. No CDN, sponsorship platform, or third-party identity host. |
| Kindle | https://read.amazon.com/ ; https://digprjsurvey.amazon.com/csad/help/node/GCQEMKHLBENNKWU2 | `read.amazon.com` | Kindle for Web reader only. Amazon retail, account and general help infrastructure are not assigned to Kindle. |
| Amazon Pay | https://pay.amazon.com/ | `pay.amazon.com` | Dedicated payment surface. Developer callbacks/API hosts require separate official endpoint evidence. |
| IMDb | https://www.imdb.com/ ; https://www.imdb.com/pressroom/about/ | `www.imdb.com` | IMDb web product only; IMDbPro and Box Office Mojo remain separate products. |
| Facebook | https://www.meta.com/facebook-app/ ; https://www.facebook.com/ | `www.facebook.com` | Product link is confirmed by Meta; Meta Account Center, link redirect and shared infrastructure excluded. |
| Instagram | https://www.meta.com/instagram/ ; https://www.instagram.com/ | `www.instagram.com` | Product link is confirmed by Meta; shared Meta account and cross-app infrastructure excluded. |
| WhatsApp | https://www.meta.com/whatsapp/ ; https://www.whatsapp.com/ | `www.whatsapp.com` | Consumer web surface only; Business/API hosts require independent service-specific evidence. |
| Threads | https://www.threads.com/ ; https://about.fb.com/news/2025/04/new-features-threads-web-experience/ | `www.threads.com` | Current web experience; historical `threads.net` is deliberately excluded. |
| Meta AI | https://meta.ai/ (direct entry returns an automated 403 challenge in Source CI); https://ai.meta.com/meta-ai/assistant/ (bound evidence input) | `meta.ai` | Standalone web assistant only. AI embedded in Facebook, Instagram, WhatsApp or Messenger does not create duplicate service host ownership. |
| Meta Horizon | https://horizon.meta.com/ ; https://www.meta.com/help/ | `horizon.meta.com` | Independent Horizon web entry; Meta Quest store/device/account surfaces excluded. |
| Meta Quest | https://www.meta.com/technologies/ ; https://www.meta.com/help/quest/ | *(none)* | Device candidate only. No independent routable web-service host has been established; retained separately in `config/non_routable_candidates.yaml`, not registered as a Source service. |

## Evidence and qualification gates

- The official links above establish product identity and candidate entry points; they do not prove every API, media, CDN, telemetry, login, storage, or tenant endpoint.
- The exact host lists are intentionally narrow. No wildcard suffix, root-wide Meta/Amazon account host, CDN, ASN, customer bucket, tenant hostname, or guessed endpoint is included.
- The eleven routable entries are registered in `config/services.yaml` and `config/self_built_services.yaml`; the same eleven have enabled `review` entries in `config/source_canary_state.yaml`.
- Quest is deliberately not a routable Source service and therefore has no lifecycle row; its non-routable disposition is recorded separately.
- Meta AI's direct `https://meta.ai/` entry returned an automated HTTP 403 challenge during Source CI, so it remains documented as an official entry but is excluded from automated `source_bindings`; the accessible official Meta AI assistant page is the active fetch input.
- Source-generated content hashes and retrieval timestamps are intentionally **not asserted in this document**. They must come from the actual Source fetcher and immutable snapshot manifest, not from copied search snippets or hand-authored placeholders.
- No candidate in this wave is added to Collection bindings, LKG pointers, Durable Bridge defaults, Canary, or Production by this change.

## Next acceptance steps

1. Pass Source CI, including schema validation, official fetches, exact-host filtering, conflict audit, and generator determinism.
2. Inspect each generated snapshot's source URL, resolved URL, retrieval timestamp, response SHA-256, extracted host set, and service-scoped evidence linkage.
3. Add positive and negative exact-host probes for each verified endpoint, including explicit cross-service/shared-infrastructure negatives.
4. Persist immutable candidate Releases and Durable Bridge evidence only after the generated source chain is complete; retain all service lifecycles at `review` pending qualification.
5. Promote no service until Source qualification, Collection materialization, overlap, seven-client and Production gates independently pass.
