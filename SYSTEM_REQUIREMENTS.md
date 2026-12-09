# VoxStream AI — System Requirements

Version: 1.0 | Status: Proposed specification | Target: Procucev AI Tech Hiring Assignment

## 1. Objective and scope
Build a deployed web application that transcribes microphone speech progressively, including Hindi-English code-switching, and persists editable transcription history in a relational database. The system must produce visible results before recording stops. Translation, speaker diarization and text-to-speech (TTS) are not core requirements; the assignment's TTS reference is ambiguous and should be treated as optional unless clarified.

## 2. Technology stack
| Layer | Selection |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Audio capture | Web Audio API, AudioWorklet |
| Backend | Python 3.11+, FastAPI, Pydantic |
| Transport | HTTPS REST and WSS |
| Recognition | Faster-Whisper, multilingual model, CTranslate2 |
| Voice activity | Silero VAD |
| Persistence | PostgreSQL, SQLAlchemy 2, Alembic |
| Testing | pytest, Vitest, Playwright |
| Delivery | Docker Compose, GitHub Actions |

Use pinned compatible dependency versions and a lockfile. Start with multilingual `small` INT8 on CPU; benchmark `base` and larger models as resources permit. Do not use English-only variants. Faster-Whisper is window-based, not native streaming; implement incremental inference explicitly.

## 3. Architecture
```mermaid
flowchart TD
 A[Browser microphone] --> B[AudioWorklet and resampling]
 B -->|Binary PCM over WSS| C[FastAPI session manager]
 C --> D[Bounded audio buffer and VAD]
 D --> E[Inference worker and STT provider]
 E --> F[Transcript stabilization]
 F -->|Partial and final events| A
 F --> G[Persistence service]
 G --> H[(PostgreSQL)]
 A -->|REST CRUD| I[History API]
 I --> H
```
Separate transport, domain logic, inference and persistence. Load model once per inference process; do not load per connection. Run blocking inference outside the ASGI event loop. Use bounded worker concurrency and explicit overload responses. Single-instance deployment is sufficient for MVP; multi-instance deployments require session affinity or shared session coordination.

## 4. Functional requirements
| ID | Requirement |
|---|---|
| FR-01 | Request microphone permission and expose recording status. |
| FR-02 | Stream audio while recording; display provisional and committed text separately. |
| FR-03 | Transcribe English, Hindi and mixed speech without intentionally translating. |
| FR-04 | Stop recording, flush remaining audio, persist final text and acknowledge completion. |
| FR-05 | List, view, create, edit and delete owned transcripts. |
| FR-06 | Persist records across reloads and service restarts. |
| FR-07 | Handle permission denial, silence, overload, disconnect and inference failure. |
| FR-08 | Provide publicly accessible HTTPS deployment and reproducible GitHub repository. |
| FR-09 | Isolate users through authenticated or signed anonymous sessions. |

## 5. Audio and inference pipeline
1. Obtain microphone using `getUserMedia` after user action. Capture actual device sample rate and downmix to mono.
2. Resample to 16 kHz with an appropriate anti-aliasing resampler; encode signed PCM16 little-endian. Send 20–100 ms frames (50 ms default, 1600 bytes).
3. Validate frame alignment and size; track sample offsets and enforce bounded buffers.
4. Apply VAD; retain short pre-roll to avoid clipping speech onset. Initial tuning: 200 ms pre-roll, 600 ms silence endpoint, 2–4 s inference window, 0.5–1 s overlap. These are configurable starting values, not measured optimums.
5. Run multilingual transcription with `task=transcribe`. Default to automatic language detection; test optional Hindi hint separately. Do not promise word-level language detection or perfect mixed-script output.
6. Re-decode rolling windows and stabilize matching prefixes across successive hypotheses. Use timestamps and token/text alignment to avoid duplicate overlap. Commit only stable text or endpoint-finalized text; preserve original Unicode.
7. Replace provisional text rather than appending each hypothesis. On stop, drain queued frames, flush residual speech, persist committed text transactionally, then send completion acknowledgement.
8. On disconnect, persist committed text as interrupted where possible. Reconnect starts a new session in MVP; never silently imply lost audio was recovered.

## 6. WebSocket contract
Endpoint: `/ws/transcribe`. Authenticate ownership before accepting audio. One active recording per anonymous/user session by default.

Client control messages (JSON):
```json
{"type":"start","protocol_version":1,"sample_rate":16000,"channels":1,"encoding":"pcm_s16le","language":"auto"}
```
After `ready`, send binary PCM frames in order. Send `{"type":"stop"}` only after the final frame. Server events:
```json
{"type":"ready","session_id":"uuid","transcription_id":"uuid"}
{"type":"partial","revision":1,"text":"आज मेरी meeting"}
{"type":"final","sequence":1,"text":"आज मेरी meeting है।","start_ms":0,"end_ms":2800}
{"type":"completed","transcription_id":"uuid","status":"completed"}
{"type":"error","code":"OVERLOADED","message":"Try again later","retryable":true}
```
`partial.text` replaces the uncommitted suffix; `final` commits a segment and clears that suffix. Deduplicate finals by sequence. Use monotonically increasing revisions, validate state transitions, and never send completion before database commit. Define idle timeout, heartbeat and close codes (1008 policy, 1009 size, 1011 internal error, 1013 overload).

## 7. REST API
Prefix `/api/v1`; JSON UTF-8; consistent error envelope with code, message and request ID.
| Method | Path | Behavior |
|---|---|---|
| POST | /transcriptions | Create manual transcript; 201 |
| GET | /transcriptions | Owned history, pagination, newest first |
| GET | /transcriptions/{id} | Owned record; 404 otherwise |
| PATCH | /transcriptions/{id} | Edit title/content of non-active record |
| DELETE | /transcriptions/{id} | Delete record and segments; 204 |
| GET | /health/live | Process liveness |
| GET | /health/ready | Database and model readiness |
| GET | /transcriptions/{id}/export | Optional TXT/JSON export |

Validate title (1–200 characters), content (configurable maximum, default 100,000 characters), UUIDs and pagination (default 20, maximum 100). Return 422 for invalid input, 409 for conflicting state/version, 429 for rate limits. Use optimistic version checks for edits. Never accept client-supplied ownership or system timestamps.

## 8. Database design
Use UTC `TIMESTAMPTZ`, UUID primary keys, UTF-8 and migrations.
| Table | Columns |
|---|---|
| owners | id, created_at, expires_at (nullable for accounts) |
| transcriptions | id, owner_id FK, title, original_content TEXT, edited_content TEXT nullable, language_hint, duration_ms, status, model_name, version, created_at, updated_at |
| transcript_segments | id, transcription_id FK, sequence, text, start_ms, end_ms |

Statuses: recording, completed, interrupted, failed. Enforce unique `(transcription_id, sequence)`, nonnegative duration, valid time intervals and status checks. Index `(owner_id, created_at DESC)`. Cascade segment deletion. Original segments are immutable; edits update `edited_content`; display/export effective text using edited content when present. Keep original content only until the transcript is deleted. Persist final segments and original content atomically; repeated segment writes must be idempotent.

## 9. Non-functional requirements and acceptance targets
Targets are proposed, not benchmark results.
| Metric | Initial target |
|---|---|
| First visible partial | p95 ≤ 3 s from speech onset on selected deployment |
| Finalization | p95 ≤ 5 s after stop for bounded remaining audio |
| REST latency | p95 ≤ 500 ms for ordinary CRUD under one-user demo load |
| Concurrency | At least one reliable active session; test two and reject excess gracefully |
| Session length | 10 minutes maximum by default |
| Accessibility | Keyboard controls, visible focus, accessible labels, live status |
| Browser support | Current Chrome/Edge first; test Firefox/Safari and document limitations |

Benchmark on declared hardware, model, quantization and network. Record first-partial latency, finalization latency, real-time factor, peak RAM and mixed-language word error rate (WER) / character error rate (CER). Report normalization and test limitations. Do not claim accuracy without measurements.

## 10. Repository layout
```text
backend/app/{api,core,models,schemas,repositories,services,providers,websocket}/
backend/alembic/
backend/tests/
frontend/src/{components,pages,hooks,services,types}/
frontend/public/worklets/
docs/
.github/workflows/
docker-compose.yml
.env.example
README.md
SYSTEM_REQUIREMENTS.md
SECURITY.md
FEATURES.md
```
Provider interface: initialize, transcribe audio window, return normalized segments, close. Keep provider-specific credentials server-side. Optional cloud provider must be explicitly configured and disclosed; no silent fallback.

## 11. Infrastructure and deployment
Local: Docker Compose for frontend, API and PostgreSQL; migration job before API readiness. CPU starting estimate: 4 vCPU, 8 GB RAM for model service; benchmark and resize. GPU optional. Cache model weights in a persistent volume, pin model revision and verify licensing. Cloud: static frontend or same-origin reverse proxy, container backend with WSS support, managed PostgreSQL. Prefer same-origin deployment to simplify cookies and origin policy. Ensure HTTPS, WebSocket upgrade forwarding, sufficient idle timeout, health checks and persistent database. Free-tier suitability is unverified; measure before selecting hosting.

Environment variables: `DATABASE_URL`, `SESSION_SECRET`, `ALLOWED_ORIGINS`, `STT_PROVIDER`, `WHISPER_MODEL`, `WHISPER_DEVICE`, `WHISPER_COMPUTE_TYPE`, `MAX_SESSION_SECONDS`, `MAX_CONCURRENT_SESSIONS`, `LOG_LEVEL`. Supply placeholders only in `.env.example`.

## 12. Testing and definition of done
- Unit: PCM validation, VAD boundaries, overlap deduplication, state machine, provider mocks, authorization.
- Integration: real PostgreSQL migrations, CRUD, WebSocket start/audio/stop, disconnect, idempotency and ownership.
- E2E: microphone permission flow (synthetic audio fixture), live partial before stop, final persistence, reload, edit, delete.
- Model evaluation: at least 10 consented or synthetic Hinglish utterances plus Hindi-only, English-only, silence, noise and rapid speech; publish actual results.
- Security: cross-owner access, invalid origin, oversized frames, rate limits and secret scanning.
- Deployment smoke test: public HTTPS URL, live recording, history CRUD and persistence after restart.

Deliver GitHub repository, deployed URL, setup instructions, architecture, API documentation, known limitations and measured demo results. Submit separately by email with resume and truthful hiring-question answers. Do not fabricate prior pull requests or performance results.
