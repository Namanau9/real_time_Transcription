# Deployment

Choose a host with Docker Compose, WebSocket support, persistent disk and enough CPU/RAM for the recognition model. Start evaluation at 4 vCPU and 8 GB RAM. The measured laptop results miss the latency goals. Size from a real benchmark before announcing a public demo.

## Local Deployment (Docker Compose)

1. Point a hostname at the host, allow inbound TCP 80/443, and restrict administrative access. Keep the database and model backend off public ports.
2. Follow README.md to configure independent secrets. Set PUBLIC_HOST to the bare hostname, ALLOWED_ORIGINS to its exact HTTPS origin and COOKIE_SECURE=true. Store production secrets using the hosting platform. Keep one API process. For a remote managed database, supply separate runtime and migration URLs and require TLS with trusted certificate verification. The stock Compose migration job targets its local private postgres service.
3. Run `docker compose -f docker-compose.yml -f docker-compose.production.yml up --build -d`. Caddy obtains a certificate and forwards WebSocket upgrades. Named volumes hold model weights, PostgreSQL and certificate state. Frontend also binds to loopback for local administration.
4. Check live and ready through the public hostname. Test cookie Secure/HttpOnly/SameSite, HTTPS redirection, HSTS, no-store, microphone permission and denial. Speak a long mixed utterance, observe provisional text before stop, verify save, reload, edit/export/delete, and retry from a second private browser session.
5. Confirm persistence by saving a synthetic transcript, restarting the API and database with volumes intact, and reading it through the same browser. Test rollback on a staging clone. Use migration privileges only during schema changes.
6. Enable database volume encryption, TLS for remote database access and encrypted backups with a maximum 30-day retention. Restore into isolation and enforce deletions and owner expiry before reopening. Verify restore with a deleted synthetic record. Limit diagnostic logs to 14 days. Alert on sustained overload, database failures and model readiness failure.
7. Enable protected main, review CI findings, and record the verified deployment URL, hardware and measured results in TEST_REPORT.md. Keep operator and backup privileges separate. Rotating SESSION_SECRET invalidates existing anonymous sessions. Plan the associated loss of access before rotating.

The first model download needs outbound access to Hugging Face and temporary disk space. Retain the cache between restarts. The default model revision is pinned. Docker Compose and public TLS were not run on the local Windows host. No hosting account or paid resources were provisioned.

Hosted Linux CI has exercised Compose startup, migrations, real inference, recording, CRUD and restart persistence. The CPU runtime uses pinned Wolfi and Python packages with manylinux wheels. Public HTTPS and the production database recovery procedure still need deployment-side verification. The model cache measured 463.69 MiB on the evaluation host.

---

## Free Cloud Deployment (Vercel + Render + Neon)

For zero-cost hosting, use the following architecture:

- **Frontend:** Vercel (React + Vite, static + SPA)
- **Backend:** Render Free Web Service (FastAPI, Docker)
- **Database:** Neon PostgreSQL (serverless, SSL)
- **AI Inference:** Gemini Live API (free tier)

### Quick Start

See [FREE_DEPLOYMENT.md](FREE_DEPLOYMENT.md) for complete step-by-step instructions.

### Required Configuration Files

| File | Purpose |
|------|---------|
| `backend/Dockerfile.cloud` | Lightweight Docker image (no faster-whisper, ctranslate2, PyTorch) |
| `backend/requirements.cloud.txt` | Cloud dependencies (google-genai, no ML deps) |
| `backend/constraints.cloud.txt` | Pinned cloud dependencies |
| `render.yaml` | Render service definition |
| `frontend/vercel.json` | Vercel build, routing, headers |
| `frontend/.env.example` | Frontend environment variables |

### Environment Variables

#### Backend (Render)

```env
DATABASE_URL=postgresql+asyncpg://user:pass@ep-xxx.neon.tech/neondb?sslmode=require
SESSION_SECRET=<32+ char random>
ALLOWED_ORIGINS=https://your-frontend.vercel.app
COOKIE_SECURE=true
STT_PROVIDER=gemini
GEMINI_API_KEY=<from Google AI Studio>
GEMINI_MODEL=gemini-3.5-transcribe-live
MAX_SESSION_SECONDS=180
MAX_CONCURRENT_SESSIONS=1
LOG_LEVEL=INFO
```

#### Frontend (Vercel)

```env
VITE_API_URL=https://your-backend.onrender.com/api/v1
VITE_WS_URL=wss://your-backend.onrender.com/ws/transcribe
```

### Deployment Steps Summary

1. **Neon:** Create project → copy connection string → convert to `postgresql+asyncpg://`
2. **Gemini:** Create API key at https://aistudio.google.com/apikey
3. **Render:** New Web Service → Docker → `backend/Dockerfile.cloud` → set env vars → deploy
4. **Migrations:** Run `alembic upgrade head` in Render Shell
5. **Vercel:** Import repo → Root: `frontend` → set `VITE_API_URL`, `VITE_WS_URL` → deploy
6. **Connect:** Update Render `ALLOWED_ORIGINS` to exact Vercel URL
7. **Test:** Open Vercel URL → record → verify transcription → check Library

### Free Tier Limits

| Service | Limit |
|---------|-------|
| Render Free Web Service | 750 hrs/mo, 512 MB RAM, spins down after 15 min idle |
| Neon Free Tier | 0.5 GB storage, 1 compute hr/mo, auto-suspend 5 min |
| Vercel Hobby | 100 GB bandwidth, unlimited personal projects |
| Gemini API Free | 10 RPM, 1,500 RPD, 4M tokens/min |

### Cold Start Mitigation

- Render spins down after 15 min inactivity (10-30s cold start)
- Neon suspends after 5 min (1-5s first query)
- Use uptime monitoring (e.g., UptimeRobot) to ping `/api/v1/health/live` every 10 min
- Frontend shows "Connecting..." during cold start

### Security Checklist

- [ ] `ALLOWED_ORIGINS` set to exact Vercel URL (no wildcards)
- [ ] `COOKIE_SECURE=true`
- [ ] `SESSION_SECRET` is 32+ chars, stored as secret
- [ ] `GEMINI_API_KEY` stored as secret (never in frontend)
- [ ] `DATABASE_URL` uses `sslmode=require`
- [ ] CORS headers configured in `vercel.json`
- [ ] CSP, HSTS, X-Content-Type-Options via `vercel.json`
- [ ] Permissions-Policy: microphone=(self)

---

## Local Development with Cloud Provider

To test Gemini locally without deploying:

```sh
cd backend
cp .env.example .env
# Edit .env: STT_PROVIDER=gemini, GEMINI_API_KEY=your-key
docker compose up --build -d
```

This uses the local Dockerfile (with faster-whisper) but the cloud provider. For a true local test, the full local stack with faster-whisper remains the default.

---

## Provider Selection

| Provider | Use Case | Dependencies |
|----------|----------|--------------|
| `faster-whisper` | Local, offline, GPU optional | faster-whisper, ctranslate2, PyTorch, ONNX Runtime |
| `gemini` | Cloud, free tier, real-time streaming | google-genai only |

Set `STT_PROVIDER` to switch. Only the selected provider initializes.