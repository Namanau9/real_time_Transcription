# VoxStream AI — Security Policy and Requirements

Status: Proposed controls; implementation and verification pending. This document is not a claim of security certification.

## 1. Threat model
Assets: microphone audio, transcripts, session credentials, database, model weights, API keys and compute capacity. Trust boundaries: browser, public API/WSS, inference worker, database and optional external provider.

| Threat | Required mitigation |
|---|---|
| Unauthorized transcript access / IDOR | Owner-scoped queries on every read, update, delete and export |
| Cross-site WebSocket hijacking | Validate Origin against explicit allowlist and authenticate session |
| XSS from transcript text | Render as text; never inject raw HTML |
| SQL injection | Parameterized ORM queries; no concatenated SQL |
| Resource exhaustion | Frame, buffer, duration, connection and inference concurrency limits |
| Secret leakage | Server-only environment secrets, redacted logs, secret scanning |
| Audio privacy loss | Explicit consent, ephemeral audio, no silent third-party fallback |
| Dependency/model compromise | Pin dependencies and model revisions, scan images and packages |

## 2. Identity and authorization
MVP may use anonymous signed sessions instead of full account registration. Issue a high-entropy opaque session identifier using Secure, HttpOnly, SameSite cookies; validate signature and expiry server-side. Store ownership in PostgreSQL. Default session lifetime: 7 days, configurable and disclosed. Same-origin hosting is preferred. For cross-origin deployment use explicit credentialed CORS, appropriate cookie settings and CSRF defenses; never wildcard credentialed origins. A lost anonymous cookie may mean lost access; disclose this limitation. Optional registered accounts must use established authentication libraries and secure password hashing (Argon2id if passwords are used).

Authorize every REST and WebSocket operation against the current owner. UUIDs are not authorization. Return 404 for inaccessible records. Reject client attempts to set owner IDs or system fields. Protect state-changing REST requests with CSRF tokens and origin checks as appropriate. Do not put credentials in URLs. Rotate session signing keys with a controlled invalidation plan.

## 3. Transport and browser security
Require HTTPS and WSS in production. Use modern TLS, HSTS after HTTPS validation, CSP restricting scripts and connection origins, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, and `frame-ancestors 'none'`. Set `Permissions-Policy: microphone=(self)` unless a documented embedding requirement exists. Avoid caching private API responses (`Cache-Control: no-store`). Render transcripts as plain text, escape export formats appropriately and avoid unsafe HTML. Stop all microphone tracks on stop, error, navigation and component unmount. Do not request microphone access automatically on page load.

## 4. WebSocket and abuse controls
Authenticate before upgrade and validate browser Origin. Enforce protocol version, allowed message types and start/stop state transitions. Reject audio before ready or after stop. Validate PCM alignment and size. Proposed configurable defaults:
| Control | Default |
|---|---|
| Audio frame maximum | 8 KiB |
| Control JSON maximum | 4 KiB |
| Audio throughput | 64 KiB/s with bounded burst |
| Buffered audio per session | 30 seconds / 960,000 bytes PCM |
| Recording duration | 600 seconds |
| Idle timeout | 60 seconds |
| Active streams per owner | 1 |
| Global active inference sessions | 1 initially; benchmark before raising |
| REST request rate | 60/min per owner, additional IP limits |
| Session starts | 10/hour per owner, additional IP limits |
| REST body maximum | 1 MiB |

Apply backpressure or terminate with explicit error when limits are exceeded; do not silently drop speech. Bound queues, task lifetimes and inference timeouts. Clean up disconnected sessions and release resources. Rate limits must be enforced at a trusted proxy or server, not only frontend. Trust forwarded IP headers only from configured proxies. Use distributed limits if scaling across instances.

## 5. Data privacy and retention
Before recording, explain that microphone audio is transmitted to the server and transcript text is saved. Obtain consent for recording other people where required. Do not record in the background. Default: raw audio stays in bounded memory and is discarded after processing; no raw audio files or audio logs. Clear buffers on completion or failure. Do not claim secure memory erasure. Persist only transcript text, timestamps, model metadata and ownership data needed for functionality.

Default proposed retention: anonymous transcripts expire after 7 days unless a different policy is explicitly configured and disclosed. Implement scheduled cleanup for expired owners and records. Provide deletion of individual transcripts; delete segments and edited/original text together. Explain backup retention (proposed maximum 30 days), and ensure restored backups reapply deletions/expiry before serving traffic. Encrypt database transport and use hosting-provider encryption at rest. Do not send transcripts to analytics or external AI providers without explicit configuration and disclosure. If external STT is enabled, document provider, destination, retention and consent implications. No silent provider fallback.

## 6. Database and API hardening
Use separate least-privilege runtime and migration roles. Runtime role must not have schema administration privileges. Use parameterized SQLAlchemy operations, schema constraints, transactions and ownership filters. Keep PostgreSQL private where possible; require TLS for remote connections. Validate payload sizes, Unicode, IDs and pagination. Restrict PATCH fields and use version checks. Do not expose stack traces, database URLs or internal model paths. Disable or restrict production debug/admin endpoints; public health checks expose only minimal status. Protect backups and test restoration.

## 7. Secrets, supply chain and deployment
Never commit `.env`, tokens, database dumps, recordings or private test data. Use platform secret storage; rotate exposed secrets immediately. Use separate development and production credentials. Pin dependencies, model revision and container base image; review model licenses. Prefer trusted model repositories and avoid arbitrary remote code execution. Run containers as non-root with minimal privileges, read-only filesystem where practical, limited writable model cache and CPU/RAM limits. Scan dependencies and images in CI (pip-audit, npm audit, Trivy or equivalents); use secret scanning such as Gitleaks. Review findings rather than treating scanner output as proof of safety. Use least-privilege CI tokens and protected main branch.

## 8. Logging and incident response
Log request IDs, event type, sanitized error codes, duration, queue depth and model performance. Do not log raw audio, transcript text, cookies, authorization headers or secrets. Restrict log access and configure short retention (proposed 14 days). Alert on sustained overload, authorization failures, abnormal session starts and database failures.

Incident workflow: contain affected service, revoke credentials, preserve sanitized evidence, assess exposure, patch, test, restore safely and notify affected parties where appropriate. Record root cause and preventive actions. Do not promise a response SLA that the maintainer cannot meet.

## 9. Security verification checklist
- [ ] Cross-owner GET/PATCH/DELETE/export denied.
- [ ] Unauthorized WebSocket and unexpected Origin rejected.
- [ ] Invalid protocol transitions, malformed frames and oversized payloads rejected.
- [ ] Rate limits, queue limits and disconnect cleanup verified.
- [ ] Transcript XSS payload displayed literally.
- [ ] SQL injection inputs cannot change query semantics.
- [ ] Microphone stops on every terminal path.
- [ ] Raw audio and sensitive text absent from logs and storage.
- [ ] Deletion and expiry cascade verified against real PostgreSQL.
- [ ] Production TLS, cookie attributes and security headers checked.
- [ ] Dependency, container and secret scans reviewed.

## 10. Vulnerability reporting
Report privately through GitHub Security Advisories if enabled, or the maintainer's verified private contact listed in the repository. Do not publish exploit details or user data in public issues. Include affected version, impact, reproduction steps using synthetic data and suggested mitigation. Do not access other users' data or perform denial-of-service testing against the public demo. Supported versions: latest maintained demo release; update this policy when releases and a reporting channel are established.

## 11. Known limitations
Anonymous sessions are not equivalent to full account security. A public demo has finite compute capacity. Recognition can be inaccurate and should not be used as an authoritative record without review. Retention cleanup, backups, scanning and monitoring are requirements until implemented and tested. This specification does not establish legal or regulatory compliance.
