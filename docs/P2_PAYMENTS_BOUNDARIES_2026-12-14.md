# P2 Payments Service-Tree Discovery — 2026-12-14

This is a **candidate discovery and boundary-registration change**. It does not qualify services, create Collection bindings, alter LKG pointers, or promote any candidate beyond lifecycle `review`.

## Existing payment candidates

The current Source tree already contains separate candidates for Alipay, Amazon Pay, Venmo, and Stripe Dashboard. Their existing domains and release identities are left unchanged in this batch. Stripe Dashboard remains distinct from the API endpoint.

## Newly registered official candidates

| Service ID | Product surface | Official evidence input | Exact host candidate boundary | Notes |
|---|---|---|---|---|
| `paypal` | PayPal consumer wallet and person-to-person payment surface | [PayPal send and receive money](https://www.paypal.com/us/digital-wallet/send-receive-money) | `www.paypal.com` | Does not claim API, developer portal, Xoom, Venmo, or Braintree hosts. |
| `paypal-api` | PayPal REST API | [Current PayPal API requests](https://developer.paypal.com/api/rest/requests/); [pinned PayPal OpenAPI spec](https://raw.githubusercontent.com/paypal/paypal-rest-api-specifications/1d6f9b9ef2c04cac3e06762addbcb02c5cf93a01/openapi/payments_payment_v2.json) | `api-m.paypal.com` | Live API base host only. The documented sandbox host `api-m.sandbox.paypal.com` is excluded from the production candidate boundary. The Source fetch binding uses PayPal's pinned official OpenAPI JSON because the Developer portal page currently fails in the Source runner's HTTP fetcher; the current Developer documentation remains the primary cross-check. |
| `xoom` | Xoom international money transfer | [About Xoom](https://www.xoom.com/about) | `www.xoom.com` | Xoom is identified by its own official site as a PayPal service. Help-center and PayPal parent hosts are not added to Xoom's routable boundary. |
| `braintree` | Braintree payment gateway and Control Panel | [Braintree production and sandbox FQDN list](https://developer.paypal.com/braintree/docs/reference/general/braintree-ip-addresses/); [Braintree sandbox and production Control Panel URLs](https://developer.paypal.com/braintree/articles/get-started/try-it-out/) | `api.braintreegateway.com`, `www.braintreegateway.com`, `gstatic.braintreegateway.com`, `payments.braintree-api.com` | These four production FQDNs are explicitly enumerated by Braintree. All sandbox FQDNs are excluded. |
| `stripe-api` | Stripe REST API | [Stripe API reference](https://docs.stripe.com/api) | `api.stripe.com` | Stripe documents this as the API base URL. Dashboard stays in its existing service record. |

## PayPal REST API evidence detail

The current [PayPal API requests documentation](https://developer.paypal.com/api/rest/requests/) explicitly identifies `https://api-m.paypal.com` as the live production base URL and `https://api-m.sandbox.paypal.com` as the sandbox base URL. The Source evidence binding points to the immutable PayPal-maintained OpenAPI file at repository commit `1d6f9b9ef2c04cac3e06762addbcb02c5cf93a01`; its `servers` entry identifies the same live host. The PayPal specifications repository notes that its files can lag behind the Developer portal, so this pinned artifact is used as a deterministic extraction input and is cross-checked against the current Developer documentation. No sandbox host is added.

## Boundary decisions

- Use exact-host allowlists only. No wildcard suffixes are introduced.
- Do not infer hosts from parent-company ownership, DNS providers, CDNs, ASN ranges, analytics, authentication redirects, or embedded checkout code.
- The PayPal API and consumer web surface are separate service IDs because the official documentation identifies a dedicated REST API base host.
- Xoom and Braintree are maintained as separate product services, not merged into PayPal's main consumer host set.
- Stripe API is separate from the existing Stripe Dashboard candidate. The official API reference identifies `https://api.stripe.com` as its base URL.
- The sandbox API hosts documented for PayPal and Braintree are deliberately excluded from the production candidate rules.

## Evidence and release gates

The URLs above establish official product identity and candidate host boundaries. Source must still perform its own official fetch and record the retrieved response hash, timestamp, parsed host set, and service-scoped evidence linkage. A page's allowlisted string is not, by itself, proof that every host on the allowlist was extracted.

For each new service, the next gates are:
1. Source Engine official fetch and evidence completeness.
2. Exact-host positive and negative tests, including cross-service contamination checks.
3. Snapshot schema, content checksum, provenance, and deterministic generation checks.
4. Immutable Release creation and Durable Bridge persistence.
5. Separate Collection overlap, client generation, Canary, and Production qualification.

All five newly registered candidates start and remain at lifecycle `review`. No Collection registry, LKG, Canary, or Production state is changed by this document or its candidate registrations.
