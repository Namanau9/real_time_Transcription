# Free Cloud Deployment Guide

This guide provides exact steps to deploy VoxStream AI to **Vercel (frontend)**, **Render (backend)**, and **Neon (PostgreSQL)** at zero cost.

---

## Architecture Overview

```
┌─────────────────┐     HTTPS/WSS      ┌─────────────────┐
│   Vercel        │ ◄─────────────────► │   Render        │
│   (Frontend)    │                     │   (Backend)     │
│   React + Vite  │                     │   FastAPI       │
└─────────────────┘                     └────────┬────────┘
                                                  │
                                         asyncpg (SSL)
                                                  ▼
                                         ┌─────────────────┐
                                         │   Neon          │
                                         │   (PostgreSQL)  │
                                         └─────────────────┘

Gemini Live API (Google) ◄─── Real-time transcription ───► Backend
```

---

## Prerequisites

- GitHub account
- Google account (for Gemini API)
- Render account (free tier)
- Vercel account (free tier)
- Neon account (free tier)

---

## Step 1: Create a Neon PostgreSQL Database

1. Go to https://console.neon.tech and sign up/sign in
2. Click **Create a project**
3. Configure:
   - **Project name:** `voxstream` (or your choice)
   - **PostgreSQL version:** 16 (default)
   - **Region:** Choose closest to your users (e.g., `us-east-1`, `eu-central-1`)
4. Click **Create project**
5. Once created, copy the **Connection string** from the dashboard
   - Format: `postgresql://user:password@ep-xxx.region.aws.neon.tech/neondb?sslmode=require`
   - **Important:** The connection string must use `postgresql+asyncpg://` for SQLAlchemy
   - Convert it: `postgresql+asyncpg://user:password@ep-xxx.region.aws.neon.tech/neondb?sslmode=require`

---

## Step 2: Create a Gemini API Key

Follow the [GEMINI_SETUP.md](GEMINI_SETUP.md) guide:

1. Go to https://aistudio.google.com/apikey
2. Create API key in a new project
3. Copy the key (you won't see it again)
4. Verify free tier eligibility

---

## Step 3: Fork/Clone the Repository

1. Fork https://github.com/Namanau9/real_time_Transcription to your GitHub account
   OR
2. Clone and push to your own repository:

```sh
git clone https://github.com/Namanau9/real_time_Transcription.git voxstream
cd voxstream
git remote rename origin upstream
git remote add origin https://github.com/YOUR_USERNAME/voxstream.git
git push -u origin main
```

---

## Step 4: Deploy Backend on Render

### 4.1 Create a New Web Service

1. Go to https://dashboard.render.com and sign in
2. Click **New** → **Web Service**
3. Connect your GitHub repository (`YOUR_USERNAME/voxstream`)
4. Configure:
   - **Name:** `voxstream-api` (or your choice)
   - **Region:** Same as Neon (e.g., `Oregon (US West)`)
   - **Branch:** `main`
   - **Runtime:** `Docker`
   - **Dockerfile Path:** `backend/Dockerfile.cloud`
   - **Docker Context:** `backend`
   - **Plan:** `Free`

### 4.2 Set Environment Variables

In the Render service settings → **Environment**, add:

| Key | Value | Secret? |
|-----|-------|---------|
| `DATABASE_URL` | `postgresql+asyncpg://user:password@ep-xxx.region.aws.neon.tech/neondb?sslmode=require` | **Yes** |
| `SESSION_SECRET` | (Generate: `openssl rand -hex 32`) | **Yes** |
| `ALLOWED_ORIGINS` | `https://your-frontend.vercel.app` | No |
| `COOKIE_SECURE` | `true` | No |
| `STT_PROVIDER` | `gemini` | No |
| `GEMINI_API_KEY` | Your Gemini API key | **Yes** |
| `GEMINI_MODEL` | `gemini-3.5-transcribe-live` | No |
| `MAX_SESSION_SECONDS` | `180` | No |
| `MAX_CONCURRENT_SESSIONS` | `1` | No |
| `LOG_LEVEL` | `INFO` | No |

**Critical:** Set `ALLOWED_ORIGINS` to your **exact Vercel frontend URL** (e.g., `https://voxstream.vercel.app`). Do not use wildcards.

### 4.3 Deploy

1. Click **Create Web Service**
2. Wait for the build to complete (2-5 minutes)
3. Note the service URL: `https://voxstream-api.onrender.com` (or your chosen name)

### 4.4 Run Database Migrations

The first deploy will fail the health check because tables don't exist. Run migrations manually:

**Option A: Render Shell (Recommended)**
1. In Render dashboard → your service → **Shell**
2. Run:

```sh
cd /app
python -m alembic upgrade head
```

**Option B: One-off Job**
1. In Render dashboard → **New** → **Job**
2. Connect same repo
3. **Runtime:** `Docker`, **Dockerfile:** `backend/Dockerfile.cloud`
4. **Command:** `python -m alembic upgrade head`
5. Run once, then delete the job

**Option C: Local with Neon URL**
```sh
cd backend
DATABASE_URL="postgresql+asyncpg://..." python -m alembic upgrade head
```

### 4.5 Verify Backend Health

```sh
curl https://your-backend.onrender.com/api/v1/health/live
curl https://your-backend.onrender.com/api/v1/health/ready
```

Both should return `{"status": "live"}` and `{"status": "ready"}` respectively.

---

## Step 5: Deploy Frontend on Vercel

### 5.1 Import Project

1. Go to https://vercel.com/dashboard and sign in
2. Click **Add New...** → **Project**
3. Import your GitHub repository (`YOUR_USERNAME/voxstream`)
4. **Framework Preset:** Vite (auto-detected)
5. **Root Directory:** `frontend`
6. Click **Deploy**

### 5.2 Set Environment Variables

In Vercel project settings → **Environment Variables**, add:

| Key | Value | Environment |
|-----|-------|-------------|
| `VITE_API_URL` | `https://your-backend.onrender.com/api/v1` | Production, Preview |
| `VITE_WS_URL` | `wss://your-backend.onrender.com/ws/transcribe` | Production, Preview |

**Important:** Use the exact Render backend URL from Step 4.3.

### 5.3 Configure Build Settings

The `vercel.json` in `frontend/` handles:
- SPA routing rewrites
- Security headers
- Worklet and asset caching

No additional configuration needed.

### 5.4 Deploy and Verify

1. Click **Deploy** (or wait for auto-deploy)
2. Once deployed, note the URL: `https://your-frontend.vercel.app`
3. Open the URL — you should see the VoxStream studio

---

## Step 6: Connect Frontend and Backend

### 6.1 Update Render ALLOWED_ORIGINS

1. In Render dashboard → your backend service → **Environment**
2. Update `ALLOWED_ORIGINS` to your **exact Vercel URL**:
   ```
   https://your-frontend.vercel.app
   ```
3. Save changes → Render will auto-redeploy

### 6.2 Test the Full Stack

1. Open `https://your-frontend.vercel.app`
2. Click **Start recording**
3. Grant microphone permission
4. Speak in Hindi, English, or mixed
5. Observe live transcription (partial → final)
6. Click **Stop recording**
7. Verify **Saved** status appears
8. Go to **Library** → verify transcript persists
9. Test **Edit**, **Export**, **Delete**

---

## Step 7: Configure Custom Domain (Optional)

### Vercel (Frontend)
1. Vercel project → **Settings** → **Domains**
2. Add your domain → follow DNS instructions

### Render (Backend)
1. Render service → **Settings** → **Custom Domains**
2. Add your domain → follow DNS instructions
3. Update `ALLOWED_ORIGINS` and Vercel env vars to use the custom domain

---

## Environment Variable Reference

### Backend (Render)

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | Neon connection string with `postgresql+asyncpg://` and `sslmode=require` |
| `SESSION_SECRET` | Yes | 32+ char random string (`openssl rand -hex 32`) |
| `ALLOWED_ORIGINS` | Yes | Exact Vercel frontend origin (no wildcards) |
| `COOKIE_SECURE` | Yes | `true` for HTTPS |
| `STT_PROVIDER` | Yes | `gemini` or `faster-whisper` |
| `GEMINI_API_KEY` | If gemini | From Google AI Studio |
| `GEMINI_MODEL` | If gemini | `gemini-3.5-transcribe-live` |
| `WHISPER_MODEL` | If whisper | `small`, `base`, `medium`, `large-v3` |
| `WHISPER_DEVICE` | If whisper | `cpu` or `cuda` |
| `WHISPER_COMPUTE_TYPE` | If whisper | `int8`, `float16`, `float32` |
| `MAX_SESSION_SECONDS` | No | Default `180` (cloud), `600` (local) |
| `MAX_CONCURRENT_SESSIONS` | No | Default `1` |
| `LOG_LEVEL` | No | `INFO`, `DEBUG`, `WARNING` |

### Frontend (Vercel)

| Variable | Required | Description |
|----------|----------|-------------|
| `VITE_API_URL` | Yes | `https://backend.onrender.com/api/v1` |
| `VITE_WS_URL` | Yes | `wss://backend.onrender.com/ws/transcribe` |

---

## Free Tier Limits

| Service | Limit |
|---------|-------|
| **Render Free Web Service** | 750 hours/month, spins down after 15 min inactivity, 512 MB RAM, 0.1 CPU |
| **Neon Free Tier** | 0.5 GB storage, 1 compute hour/month, auto-suspend after 5 min |
| **Vercel Hobby** | 100 GB bandwidth, unlimited personal projects |
| **Gemini API Free Tier** | 10 RPM, 1,500 RPD, 4M tokens/min |

### Cold Start Handling

- **Render:** First request after spin-down takes 10-30 seconds
- **Neon:** First query after suspend takes 1-5 seconds
- **Frontend:** Shows "Connecting..." during cold start
- **Mitigation:** Health checks keep Render warm; consider a cron job to ping `/health/live` every 10 minutes

---

## Troubleshooting

### Backend fails to start
- Check Render logs for `DATABASE_URL` format errors
- Verify `postgresql+asyncpg://` prefix and `sslmode=require`
- Ensure `SESSION_SECRET` is 32+ characters

### WebSocket connection fails
- Verify `ALLOWED_ORIGINS` matches Vercel URL exactly (including `https://`)
- Check `COOKIE_SECURE=true`
- Browser console: Look for CORS or WebSocket upgrade errors

### Transcription not working
- Verify `GEMINI_API_KEY` is set in Render (not Vercel!)
- Check `STT_PROVIDER=gemini`
- Render logs: Look for `gemini-3.5-transcribe-live` connection messages

### Database migration fails
- Run `python -m alembic upgrade head` in Render Shell
- Verify Neon allows connections from Render IPs (default: allow all)

### Frontend shows "Session expired"
- Clear browser cookies for the domain
- Verify `SESSION_SECRET` matches between deploys (it shouldn't change)
- Check cookie `Secure`, `HttpOnly`, `SameSite=Strict` attributes

---

## Verification Checklist

- [ ] Neon database created and connection string works
- [ ] Gemini API key created and has Live API access
- [ ] Render backend builds and deploys successfully
- [ ] Alembic migrations run (`alembic upgrade head`)
- [ ] `/api/v1/health/ready` returns `{"status": "ready"}`
- [ ] Vercel frontend builds and deploys successfully
- [ ] `ALLOWED_ORIGINS` set to exact Vercel URL
- [ ] Frontend loads at Vercel URL
- [ ] Microphone permission granted
- [ ] Live transcription appears while speaking
- [ ] Stop recording → "Saved" confirmation
- [ ] Library shows transcript after reload
- [ ] Edit, Export, Delete work
- [ ] Second browser session cannot access first session's data

---

## Cost Summary

| Component | Monthly Cost |
|-----------|-------------|
| Render Free Web Service | ₹0 |
| Neon Free PostgreSQL | ₹0 |
| Vercel Hobby | ₹0 |
| Gemini API Free Tier | ₹0 |
| **Total** | **₹0** |

---

## Next Steps

- Monitor usage in Render, Neon, Vercel, and Google AI Studio dashboards
- Set up uptime monitoring (e.g., UptimeRobot free tier)
- Consider adding a cron job to keep Render warm
- Review [SECURITY.md](SECURITY.md) for production hardening
- Document any issues in [TEST_REPORT.md](TEST_REPORT.md)