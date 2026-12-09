# VoxStream AI

A live Hindi–English transcription workspace for the Procucev AI Tech Hiring Assignment. Speak into the studio, watch tentative words change while speaking, stop to save, and open the library to review or edit the result. Model inference runs on the application server without a speech API key.

![VoxStream recording studio showing the idle microphone, live transcript and private history](docs/studio.png)

## Run locally

Install Docker Engine with the Compose plugin. Generate local secrets with `python scripts/configure_local.py`. For manual configuration, copy `.env.example` to `.env`. Generate three independent random hexadecimal secrets (for example with `openssl rand -hex 32`) for POSTGRES_PASSWORD, RUNTIME_PASSWORD and SESSION_SECRET. Replace the password marker in DATABASE_URL with the same runtime password. Keep the local origin set to http://localhost:8080.

```sh
docker compose up --build -d
docker compose ps
curl http://localhost:8080/api/v1/health/ready
```

Open [the local studio](http://localhost:8080). The first start downloads the model into a persistent volume. Recording requires engine readiness and browser microphone permission. PostgreSQL initializes the restricted login on the first empty database volume. The migration job runs before API startup. Normal shutdown with `docker compose down` preserves the named volumes.

## Architecture

```mermaid
flowchart LR
 Mic[Microphone] --> Worklet[16 kHz mono AudioWorklet]
 Worklet -->|Binary PCM over WebSocket| API[FastAPI session]
 API --> Buffer[Bounded PCM buffers]
 Buffer --> Worker[Silero VAD and Faster-Whisper worker]
 Worker --> Stabilize[Timestamped prefix stabilization]
 Stabilize -->|Partial and final events| UI[React studio]
 Stabilize -->|Transactions| DB[(PostgreSQL)]
 UI -->|Owner-scoped REST CRUD| DBAPI[History API]
 DBAPI --> DB
```

| Directory | Contents |
|---|---|
| backend/app | FastAPI entry point, session signing, database models, HTTP controls and lifecycle |
| backend/app/api, websocket | Owner-scoped library API and live stream controller |
| backend/app/providers, services | Provider interface, Whisper integration, PCM buffering and stabilization |
| backend/alembic, backend/tests | Versioned schema and pytest suite |
| frontend/src, frontend/public/worklets | React/TypeScript studio, library, detail editor and audio processor |
| frontend/e2e | Playwright microphone workflow |
| evaluation | Synthetic dataset generator, measurement script and actual per-sample results |
| deploy, .github/workflows | TLS ingress and continuous integration |

## Configuration

Configure DATABASE_URL, SESSION_SECRET and ALLOWED_ORIGINS on the server. POSTGRES_PASSWORD is the Compose bootstrap credential. RUNTIME_PASSWORD belongs to the restricted application role. COOKIE_SECURE must be true on HTTPS. SESSION_DAYS defaults to seven. STT_PROVIDER defaults to faster-whisper. Model defaults are WHISPER_MODEL=small, WHISPER_DEVICE=cpu and WHISPER_COMPUTE_TYPE=int8. For a different multilingual size set WHISPER_REVISION to its immutable repository revision. CUDA requires compatible CTranslate2, cuBLAS, cuDNN and a GPU-enabled container runtime. MAX_SESSION_SECONDS defaults to 600, MAX_CONCURRENT_SESSIONS to one. Use one backend process per instance. AUDIO_DECODE_INTERVAL_MS, AUDIO_WINDOW_MS, AUDIO_OVERLAP_MS, AUDIO_PREROLL_MS and AUDIO_ENDPOINT_MS tune recognition cadence, window length, overlap, onset padding and silence detection. AUDIO_BUFFER_SECONDS bounds pending plus rolling PCM to 30 seconds by default. INFERENCE_TIMEOUT_SECONDS bounds how long a session waits for native inference; a timed-out worker keeps its capacity slot until it returns.

## HTTP and stream contracts

POST /api/v1/session establishes a signed HttpOnly cookie and returns a CSRF token. Supply the configured Origin and X-CSRF-Token on mutations. The collection /api/v1/transcriptions supports POST and GET with offset, limit, q, order, created_on (UTC) and status. The UUID resource supports GET, PATCH with version, and DELETE. Its /export endpoint accepts format=txt, json or srt. TXT/JSON use effective text. SRT uses original timed segments. Liveness and readiness live under /api/v1/health. The schema is available at /openapi.json on the backend.

Open /ws/transcribe with the session cookie and allowed browser origin. Send a start command with protocol_version=1, sample_rate=16000, channels=1, encoding=pcm_s16le and language=auto, hi or en. Wait for ready. Stream PCM16 little-endian frames (800 samples by default). A partial replaces provisional text. A sequenced final appends committed text. Send stop after the last frame. Only completed confirms that PostgreSQL committed the recording. A new connection starts a new recording.

## Verification and operating limits

Run backend tests against a dedicated migrated PostgreSQL database (`cd backend && python -m pytest`). Install Python packages with `pip install -r requirements.in -c constraints.txt`. Run `alembic upgrade head` using a migration login. For frontend tests use `cd frontend && npm ci && npm test && npm run build`. Run Playwright with a live stack and TEST_AUDIO pointing to a PCM WAV fixture. Install the matching browser using `npx playwright install chromium`.

Two local Chromium runs measured 10.71 s and 7.98 s to visible provisional text after recording became active, and 27.16 s and 17.90 s from stop to saved. Ten synthetic mixed utterances produced 65 word edits over 64 reference words. These measurements miss the proposed performance targets and warrant human-speech evaluation before submission. Full conditions and measured limitations are in [TEST_REPORT.md](TEST_REPORT.md).

Consent is requested through the recording control. Audio is transient. Expiry deletes anonymous owners and their records. Losing the cookie loses access. An individual transcript can be deleted from its detail view. Raw audio and text are excluded from application logging. Public hosting, GPU validation and production operations are described in [DEPLOYMENT.md](DEPLOYMENT.md). See [PROGRESS.md](PROGRESS.md) for release gates and [DECISIONS.md](DECISIONS.md) for architectural choices. Future work includes deployment-specific model tuning and optional provider adapters.

