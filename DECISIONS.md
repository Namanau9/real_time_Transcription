# Architecture decisions

- The original workspace contained only the three specifications. Initialized Git and preserved them in the root commit. Feature branches fast-forward into main after each milestone.
- Use a single Uvicorn worker per deployment. One process owns the local inference model and concurrency limits. A database recording left open after process restart becomes interrupted.
- Anonymous ownership uses signed, expiring UUID cookies plus a separate HMAC CSRF token. A same-origin reverse proxy handles both HTTP and WebSocket traffic. The demo is designed for same-origin hosting.
- The browser's audio graph resamples device input to a 16 kHz context. The worklet downmixes channels, packs PCM16 and flushes its short last frame.
- Faster-Whisper includes the Silero ONNX model. Run its VAD before decoding, use word end timestamps and matching successive prefixes to advance the buffer. During load, a bounded receiver accumulates audio separately from decoding.
- Original timed segments and original text are preserved through edits. Each committed segment and its text update share one database transaction. A completed event follows the terminal status commit.
- Multilingual small uses the MIT-licensed [Systran conversion](https://huggingface.co/Systran/faster-whisper-small) at revision 536b0662742c02347bc0e980a01041f333bce120. Other supported sizes require a pinned revision. Optional external STT and TTS are deferred.
- The Windows host lacks a Docker engine. Local integration used a temporary native PostgreSQL 19 server. Compose specifies PostgreSQL 16 for deployment.


- An independent socket reader coalesces frames arriving during inference. The receiver checks pending plus rolling PCM against one shared duration budget. Peak temporary model working memory is measured separately from PCM storage.
