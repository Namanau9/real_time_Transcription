# Implementation plan and requirements traceability

The original specifications govern each gate. A gate stays open until its evidence is in TEST_REPORT.md.

| Milestone | Requirements | Dependencies and acceptance evidence |
|---|---|---|
| Foundation | FR-06, FR-08, F09 | Lock compatible dependencies. Compose starts private PostgreSQL, migrations, API and frontend. Probe liveness and DB/model readiness separately. |
| Recognition | FR-02/03, F02–04 | Reuse multilingual small INT8 and Silero, bound rolling windows, compare successive hypotheses, finalize residual audio. Measure actual mixed-speech inference. |
| Streaming | FR-01/02/04/07, F01/02/08 | Authenticate start, validate PCM, replace partials, sequence finals, bound queues, flush on stop and preserve committed text on interruption. |
| Persistence | FR-04–06/09, F05–07 | Owner-scoped transactions, immutable segments, optimistic edits, cascade deletes. Run CRUD and restart tests against PostgreSQL. |
| Interface | FR-01–07, F01–08 | User-initiated AudioWorklet, downmix/resample PCM, track cleanup, live and history/detail screens. Exercise keyboard and microphone workflows. |
| Security | FR-07/09, SECURITY sections 1–11 | Test CSRF/origin, owner isolation, expiry, input and compute limits, headers, role privileges and sanitized diagnostics. Review package/image/secret scans. |
| Evaluation | F03/08/13 | pytest, Vitest, Playwright. Evaluate ten mixed plus monolingual, technical, rapid, silence and noise samples. Measure latency percentiles, RTF, CPU/RAM, WER/CER and concurrency. |
| Delivery | FR-08, F09 | CI, Docker release, HTTPS/WSS, backup and restore, setup and release smoke test. Record public URL only after verification. |

Required interface enhancements include search, sorting, timer, waveform, copy, export and persisted theme (F10–14). P2 F15–19 are deferred. Public hosting and remote publication require a supplied destination. Resume and hiring answers belong to the applicant.
