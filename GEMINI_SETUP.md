# Gemini Live API Setup Guide

This guide explains how to obtain and configure a Gemini API key for use with VoxStream AI's real-time transcription feature.

## Prerequisites

- A Google account
- Access to Google AI Studio (https://aistudio.google.com)

## Step 1: Create a Gemini API Key

1. Open [Google AI Studio](https://aistudio.google.com) in your browser
2. Sign in with your Google account
3. Click **Get API key** in the left sidebar (or navigate to https://aistudio.google.com/apikey)
4. Click **Create API key**
5. Select **Create API key in new project** (recommended) or choose an existing Google Cloud project
6. Copy the generated API key — you will not be able to view it again

**Important:** Store this key securely. Treat it like a password.

## Step 2: Verify Free Tier Eligibility

The Gemini Live API (`gemini-3.5-transcribe-live`) is available on the **free tier** with the following limits:

- **Requests per minute (RPM):** 10
- **Requests per day (RPD):** 1,500
- **Input tokens per minute:** 4 million
- **Session duration:** Maximum 10 minutes per session

These limits are sufficient for demo and evaluation purposes. For production workloads, consider upgrading to a paid tier.

## Step 3: Configure Environment Variables

Add the following to your backend `.env` file:

```env
STT_PROVIDER=gemini
GEMINI_API_KEY=your-api-key-here
GEMINI_MODEL=gemini-3.5-transcribe-live
```

### Model Selection

The recommended model for live transcription is `gemini-3.5-transcribe-live`. This model:

- Supports real-time streaming audio input
- Returns incremental (interim) and finalized transcriptions
- Handles automatic language detection (including Hindi-English code-switching)
- Operates in `VERBATIM` mode by default (exact transcript with filler words)

**Do not use** `gemini-4-live` or `gemini-2.0-flash-live` — these are conversational agent models, not transcription models.

## Step 4: Test the Integration Locally

1. Copy `.env.example` to `.env` in the backend directory
2. Set your `GEMINI_API_KEY`
3. Set `STT_PROVIDER=gemini`
4. Run the application with Docker Compose:

```sh
docker compose up --build -d
```

5. Check the health endpoint:

```sh
curl http://localhost:8000/api/v1/health/ready
```

6. Open the studio at http://localhost:8080 and start a recording

## Step 5: Configure for Cloud Deployment

### Render (Backend)

In the Render dashboard, add these environment variables:

| Key | Value |
|-----|-------|
| `STT_PROVIDER` | `gemini` |
| `GEMINI_API_KEY` | Your API key (mark as secret) |
| `GEMINI_MODEL` | `gemini-3.5-transcribe-live` |
| `MAX_SESSION_SECONDS` | `180` |
| `MAX_CONCURRENT_SESSIONS` | `1` |

### Vercel (Frontend)

In the Vercel dashboard, add these environment variables:

| Key | Value |
|-----|-------|
| `VITE_API_URL` | `https://your-backend.onrender.com/api/v1` |
| `VITE_WS_URL` | `wss://your-backend.onrender.com/ws/transcribe` |

## Supported Languages

The `gemini-3.5-transcribe-live` model supports automatic language detection. For explicit hints, use:

- English: `en-US`
- Hindi: `hi-IN`

The VoxStream frontend sends `auto`, `hi`, or `en` which are mapped to the appropriate BCP-47 codes.

## Transcription Modes

| Mode | Description |
|------|-------------|
| `VERBATIM` (default) | Exact transcript including filler words, repetitions, false starts |
| `SMART` | Cleaned transcript with disfluency removal, formatting, punctuation |

VoxStream uses `VERBATIM` mode to preserve the original spoken content exactly as uttered.

## Rate Limit Handling

The application implements:

- **Session duration limit:** 180 seconds (3 minutes) by default in cloud mode
- **Concurrent sessions:** 1 at a time
- **Graceful quota exhaustion:** Returns `429` / `OVERLOADED` error with `retryable: true`

Monitor your usage in [Google AI Studio](https://aistudio.google.com/usage) or the [Google Cloud Console](https://console.cloud.google.com/apis/api/generativelanguage.googleapis.com/quotas).

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `GEMINI_API_KEY not set` | Verify the environment variable is set in Render/Compose |
| `403 Forbidden` | Check that the API key is valid and has Live API access |
| `429 Quota exceeded` | Wait for quota reset; reduce `MAX_SESSION_SECONDS` or `MAX_CONCURRENT_SESSIONS` |
| `Connection timeout` | Verify network connectivity to `generativelanguage.googleapis.com` |
| `Model not found` | Ensure `GEMINI_MODEL=gemini-3.5-transcribe-live` (not `gemini-4-live`) |
| Audio not transcribing | Verify microphone permission; check browser console for WebSocket errors |

## Security Notes

- **Never commit** `GEMINI_API_KEY` to version control
- Use platform secret management (Render secrets, Vercel environment variables)
- Rotate keys periodically
- The API key is only used server-side; never exposed to the frontend

## References

- [Gemini Live API Documentation](https://aistudio.google.com/docs/live-api)
- [Live Transcription Guide](https://aistudio.google.com/docs/live-api/live-transcribe)
- [Google GenAI Python SDK](https://github.com/googleapis/python-genai)
- [Free Tier Limits](https://ai.google.dev/pricing)