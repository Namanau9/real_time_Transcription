# Verification Report

## Locally Executed

Windows, Intel Core i3-1315U, Python 3.11.0, Node 24.19.0. A dedicated loopback PostgreSQL server reported version 19.0. Alembic reached revision 0001. The default pinned multilingual small model loaded on CPU with INT8 without a speech API key. Backend readiness returned HTTP 200 after both dependencies were available.

| Check | Observed Result |
|---|---|
| pytest with real PostgreSQL | 9 passed. Added duplicate segment write and expiry cascade checks. PCM shape and buffer ceiling, prefix commitment, restricted CRUD/export, CSRF, version conflict, bad origin, request size, rate limiting, model readiness, recording lifecycle and over-capacity rejection |
| Vitest | 2 passed. Worklet downmix, clipping, PCM framing and residual flush were verified. Permission denial transitions to Interrupted and closes audio context |
| TypeScript + Vite build | Passed |
| Browser E2E | 1 passed in 42.2 s using local Chrome, Playwright 1.65.2 and a synthetic mixed-language microphone WAV. Visible provisional text, stop, save, reload, edit and delete |
| Browser timing | First visible partial 10.706 s after recording control became active. Stop to saved 27.163 s. Single observation, loopback |
| pip check | No broken requirements |
| npm audit | Zero reported vulnerabilities across production and development dependencies at execution |

Playwright 1.55.1 hung while adding an AudioWorklet module. Updating the test driver fixed the browser test. A test initially expected a stable word to remain provisional despite its timestamp being outside the overlap. The fixture now places the final word inside the overlap.

## Recognition Benchmark

[evaluation/results.jsonl](evaluation/results.jsonl) contains all 14 references, model outputs and measurements, including failures. The synthetic dataset used eSpeak NG, ten Hindi/English mixed utterances, one monolingual Hindi and one monolingual English example, silence and seeded noise. One mixed sample used faster speech and one included additive noise. The quiet segments within synthesized phrases were retained. The evaluation used a single decoder session. Other verification processes shared the host.

| Metric | Observed Result |
|---|---|
| Mixed-language word error rate | 65 edits / 64 whitespace-tokenized reference words = 101.56% |
| Mixed-language character error rate | 216 edits / 329 normalized characters = 65.65% |
| Decoder real-time factor, 12 speech samples | Median 14.17, p95 19.14 |
| Final decoder flush, 12 speech samples | Median 12.41 s, p95 22.29 s |
| Simulated streaming time to first partial | Median 10.44 s, p95 17.78 s across the 12 speech samples |
| Process CPU time, 14 samples | 1,218 CPU seconds |
| Peak working set | At least 1,008,455,680 bytes observed for the evaluation process mid-run |
| Silence and standalone noise | Both yielded empty text |

RTF is decoder wall time divided by audio duration. Simulated arrival time uses 50 ms input frames and measured inference time. Browser timings above are wall-clock measurements. WER and CER use NFC, case folding and punctuation removal; word alignment splits on whitespace, character alignment includes spaces. Script differences count as errors. This synthetic sample is too small for a population-level accuracy claim. On this hardware the p95 latency targets were missed.

To reproduce, install @echogarden/espeak-ng-emscripten@0.3.5 in a temporary directory. Run `node evaluation/synthesize.mjs <absolute path to espeak-ng.js> <temporary directory>`, then run `python evaluation/measure.py <temporary directory>` with PYTHONPATH pointing to backend. Keep synthesized audio outside version control.

## New Features Verified (Gemini Live Integration)

| Feature | Status |
|---|---|
| Gemini Live API provider implementation | Implemented (`backend/app/providers/gemini.py`) |
| Provider interface abstraction | Implemented (`backend/app/providers/base.py`) |
| Dual provider architecture (faster-whisper + gemini) | Implemented (`backend/app/lifecycle.py`) |
| Environment-based provider selection | Implemented (`STT_PROVIDER` env var) |
| Cloud Dockerfile (lightweight, no ML deps) | Created (`backend/Dockerfile.cloud`) |
| Cloud requirements/constraints | Created (`backend/requirements.cloud.txt`, `constraints.cloud.txt`) |
| Render deployment config | Created (`render.yaml`) |
| Vercel deployment config | Created (`frontend/vercel.json`) |
| Frontend environment variables | Updated (`frontend/src/services.ts`, `frontend/src/recorder.ts`) |
| TypeScript declarations for Vite env | Added (`frontend/src/vite-env.d.ts`) |

### Code Quality Checks

| Check | Result |
|---|---|
| Python syntax (all modified files) | Passed |
| Python imports (all providers, lifecycle, main, websocket) | Passed |
| Frontend TypeScript compilation | Passed |
| Frontend Vite production build | Passed |
| Frontend Vitest tests | 2 passed |

## Outstanding Verification

Production HTTPS/WSS, target-host CPU/GPU performance, long-running load, authenticated backup restore, real-device recording, Firefox/Safari, production privacy and infrastructure scans require additional evidence. The deployed service and final hiring submission remain pending.

### Cloud Deployment Verification (Pending)

| Step | Status |
|---|---|
| Neon PostgreSQL database creation | Pending |
| Gemini API key creation | Pending |
| Render backend deployment | Pending |
| Alembic migrations on Neon | Pending |
| Vercel frontend deployment | Pending |
| Cross-origin CORS/WebSocket validation | Pending |
| End-to-end live transcription test | Pending |
| Free tier quota handling validation | Pending |

## Release Verification Follow-up

- The next local Playwright run passed in 30.2 s. It observed provisional text at 7.977 s and the save acknowledgement 17.904 s after stop. The browser used the same CPU model, loopback connection and synthetic mixed-language fixture.
- A separate owner completed eight sequential create/read/update/delete cycles through the loopback frontend proxy. Across the 32 HTTP requests, median latency was 15.29 ms and nearest-rank p95 was 26.32 ms.
- The default model cache blobs occupied 463.69 MiB on disk. This host has Intel UHD graphics. CUDA performance remains unmeasured.
- The idle studio had zero horizontal overflow at a 390 px viewport. The README screenshot was captured from an actual empty session at 1280 px.
- [Hosted run 48257922364](https://github.com/Namanau9/real_time_Transcription/actions/runs/48257922364) passed source and secret scanning, Compose startup, backend tests, browser E2E and the API/PostgreSQL restart persistence check. Its backend image scan reported 54 high-severity OS findings and 2 high-severity packaging-tool findings. That image was held from public deployment.
- The second browser scenario created a manual transcript containing literal markup and Hindi text, checked its TXT export, denied export to a second session, searched the title and deleted the record. It passed locally in 2.8 s including browser setup.
- The minimal Debian candidate also failed the image scan and was replaced. [Hosted run 48260460589](https://github.com/Namanau9/real_time_Transcription/actions/runs/48260460589) passed both application and supply-chain jobs using the pinned Wolfi runtime. The backend scan enforced its original HIGH/CRITICAL threshold. Passing a scanner covers the advisories and packages it recognized at scan time.
- At commit 004b512, local pytest passed 9 tests, Vitest passed 2, and both browser scenarios passed together in 35.9 s. The recording scenario observed the first provisional text at 6.957 s and confirmed saving 24.323 s after stop. A separate two-owner trial returned close code 1013 to the concurrent visitor while the first visitor completed successfully.
- [Hosted run 48261071636](https://github.com/Namanau9/real_time_Transcription/actions/runs/48261071636) passed Compose startup, migrations, restart persistence, both browser tests, source scanning and the backend image scan. Scanning the frontend image identified 28 high and 5 critical findings. The frontend runtime was switched to a pinned non-root Chainguard Nginx image for revalidation.

## Known Limitations (Gemini Provider)

1. **Session duration**: Gemini Live API limits sessions to 10 minutes. Application enforces 180s default in cloud mode.
2. **No word-level timestamps**: Live API only provides utterance-level timestamps. Frontend uses sequence numbers for ordering.
3. **No speaker diarization**: Not supported in live streaming mode.
4. **Rate limits**: Free tier 10 RPM / 1,500 RPD. Application enforces `MAX_CONCURRENT_SESSIONS=1` and `MAX_SESSION_SECONDS=180`.
5. **Smart vs Verbatim mode**: Currently uses VERBATIM mode. SMART mode would require transcript buffer replacement logic.
6. **No local fallback**: When `STT_PROVIDER=gemini`, faster-whisper is not loaded. No automatic fallback on quota exhaustion.
7. **Cold start**: Render free tier spins down after 15 min inactivity (10-30s cold start). Neon suspends after 5 min.
8. **Audio format**: Requires 16 kHz mono PCM. Frontend AudioWorklet handles resampling and downmixing.

## Files Created/Modified

### Created
- `backend/app/providers/base.py` — Provider interface and Word dataclass
- `backend/app/providers/gemini.py` — Gemini Live API provider implementation
- `backend/Dockerfile.cloud` — Lightweight cloud Docker image
- `backend/requirements.cloud.txt` — Cloud dependencies (google-genai, no ML deps)
- `backend/constraints.cloud.txt` — Pinned cloud dependencies
- `render.yaml` — Render service definition
- `frontend/vercel.json` — Vercel build, routing, headers config
- `frontend/.env.example` — Frontend environment variables
- `frontend/src/vite-env.d.ts` — TypeScript declarations for Vite env
- `GEMINI_SETUP.md` — Gemini API key setup guide
- `FREE_DEPLOYMENT.md` — Zero-cost deployment step-by-step guide

### Modified
- `backend/app/lifecycle.py` — Dual provider initialization
- `backend/app/websocket/stream.py` — Model name from STT_PROVIDER
- `backend/app/services/audio.py` — Import Provider from base
- `backend/app/providers/whisper.py` — Import Provider/Word from base
- `.env.example` — Added GEMINI_API_KEY, GEMINI_MODEL, cloud defaults
- `README.md` — Added cloud deployment section
- `DEPLOYMENT.md` — Added cloud deployment guide
- `frontend/src/services.ts` — Use VITE_API_URL
- `frontend/src/recorder.ts` — Use VITE_WS_URL
- `TEST_REPORT.md` — This file updated with new verification