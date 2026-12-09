# VoxStream AI — Feature Specification and Roadmap

Status: Planned, not implemented. Priority: P0 = assignment MVP; P1 = quality enhancements; P2 = optional expansion.

## 1. Product vision
A browser-based multilingual speech-to-text workspace that captures speech live, displays evolving transcription, and lets users manage saved transcripts. Focus on Hindi-English code-switching, responsive interaction and demonstrable engineering quality.

## 2. Feature inventory
| ID | Feature | Priority |
|---|---|---|
| F01 | Microphone capture and recording controls | P0 |
| F02 | Incremental live transcription | P0 |
| F03 | Hindi, English and mixed speech | P0 |
| F04 | Self-hosted Faster-Whisper provider | P0 |
| F05 | Automatic persistence and history | P0 |
| F06 | Complete transcript CRUD | P0 |
| F07 | Session isolation and privacy | P0 |
| F08 | Error states and resource handling | P0 |
| F09 | Public deployment and reproducible setup | P0 |
| F10 | Search, filters and pagination | P1 (pagination P0) |
| F11 | Waveform and recording timer | P1 |
| F12 | TXT, JSON and SRT export | P1 |
| F13 | Performance metrics and evaluation | P1 (basic validation P0) |
| F14 | Dark/light theme | P1 |
| F15 | Optional cloud STT provider | P2 |
| F16 | Audio file transcription | P2 |
| F17 | Text-to-speech playback | P2 |
| F18 | Registered accounts and cross-device history | P2 |
| F19 | Speaker diarization and translation | P2 |

## 3. P0 feature details
### F01 — Recording controls
Start recording only after explicit user action and microphone permission. Show connecting, recording, finalizing and idle states; prevent duplicate starts. Stop flushes pending frames and waits for server completion. Display actionable permission-denied and device-unavailable errors. Pause/resume is optional and must define timestamp behavior before implementation.

Acceptance: microphone activates only on start; stop releases tracks; repeated clicks do not create duplicate sessions.

### F02 — Live transcription
Show committed text and visually distinct provisional text. Replace provisional hypotheses as they evolve; append each final segment once. Keep the transcript readable and avoid disruptive scrolling when the user has scrolled upward. Display processing state when waiting for inference.

Acceptance: a multi-second spoken utterance produces visible text before stop; final text has no duplicated overlap in deterministic pipeline tests; remaining speech is flushed on stop.

### F03 — Multilingual recognition
Default to automatic language detection. Preserve spoken meaning without intentional translation. Support Hindi Devanagari and English Latin text in the same transcript; actual script choice and accuracy depend on model behavior. Optional language hints must not be described as guaranteed code-switching controls.

Example: `आज मेरी meeting है और मुझे presentation prepare करना है।`

Acceptance: test at least ten mixed utterances, plus monolingual Hindi and English; publish outputs and measured errors, including failures. Do not hardcode demo responses.

### F04 — Self-hosted AI inference
Run multilingual Faster-Whisper with configurable model/device/quantization. Load once, use VAD and rolling windows, stabilize text and bound inference concurrency. Keep a provider interface for future engines.

Acceptance: local and deployed application perform actual model inference without a mandatory external speech API; model readiness and failure states are observable.

### F05 — History and persistence
Automatically create a recording record, persist committed segments, and mark completion only after successful database write. Show title, preview, date, duration and status in history. Paginate records and sort newest first. Show empty, loading and error states.

Acceptance: completed transcript remains visible after browser reload and backend restart; interrupted recordings are identified rather than shown as successful.

### F06 — CRUD operations
Create via live recording or manual entry. Read history and individual records. Edit title and effective transcript text; preserve original timed segments. Delete with confirmation and cascade related segments. Prevent edits/deletes while a recording is active, or require explicit stop first.

Acceptance: all four operations persist in PostgreSQL; invalid inputs and version conflicts are handled; deleted records cannot be retrieved.

### F07 — Privacy and ownership
Use signed anonymous sessions or registered authentication. Show recording consent and retention notice. Isolate history by owner; never expose another visitor's transcripts. Do not retain raw audio by default.

Acceptance: two independent browser sessions cannot access each other's records, including direct API calls.

### F08 — Resilience
Handle silence, denied permission, lost microphone, network disconnect, model startup/failure, database failure and overload. Display clear recovery actions. Preserve already committed text when possible. Reconnection starts a new recording in MVP and explicitly indicates interruption.

Acceptance: no indefinite loading state or false saved acknowledgement; resources released after errors; overload rejected gracefully.

### F09 — Deployment
Provide public HTTPS URL, WSS transport, relational database, readiness checks, Docker Compose and README. Document model size, actual deployment hardware, limitations and setup commands.

Acceptance: evaluator can open the URL, record mixed speech, view/edit/delete history and reproduce setup from repository instructions.

## 4. P1 enhancements
| Feature | Behavior and acceptance |
|---|---|
| Search/filter | Search owned title and effective text; filter status/date; paginated results |
| Waveform/timer | Visualize actual microphone amplitude and elapsed recording time; stop animation when recording ends |
| Export | TXT and JSON use effective text; SRT uses original timed segments and is labeled accordingly if text was edited |
| Copy | Copy effective text with success/error feedback |
| Metrics | Measure first-partial latency, finalization latency, WER/CER and resource usage; no fabricated results |
| Theme | Accessible dark/light mode with persisted preference |
| UI accessibility | Keyboard controls, focus management, readable contrast and non-disruptive live announcements |

## 5. P2 enhancements
Optional external provider: explicit selection and privacy notice; normalize events to same contract. File upload: validate type, size and duration, process asynchronously, enforce resource limits. TTS: play saved text using an appropriate engine; optional because assignment wording is inconsistent. Accounts: authenticated cross-device access and account deletion. Diarization/translation: separate modes with clear labels; do not replace original transcript. These features must not delay core submission.

## 6. Screens and navigation
- Live workspace: recording controls, status, provisional/final transcript, timer, save acknowledgement and recent history.
- History: paginated records, previews, status, edit/delete actions and optional search.
- Transcript detail: full text, metadata, edit/save/cancel, delete confirmation and optional export.
- Settings (optional): theme, language hint, provider information and privacy policy. Never expose server secrets or arbitrary model paths.

## 7. User journey and state machine
```mermaid
stateDiagram-v2
 [*] --> Idle
 Idle --> Connecting: Start
 Connecting --> Recording: Ready
 Recording --> Finalizing: Stop
 Finalizing --> Completed: Database commit
 Completed --> Idle: New recording
 Connecting --> Error: Permission or connection failure
 Recording --> Interrupted: Disconnect
 Finalizing --> Error: Persistence failure
 Error --> Idle: Retry
 Interrupted --> Idle: New session
```
Normal journey: open application → consent → start → speak mixed-language sentence → observe live text → stop → confirm saved → open history → edit → delete if desired.

## 8. Edge cases
| Scenario | Expected behavior |
|---|---|
| Silence | No fabricated text; allow stop and show no-speech result |
| Very short utterance | Flush residual buffer on stop |
| Long speech without pauses | Bounded rolling windows; stable commits |
| Rapid code-switching | Preserve best model output; document recognition limitations |
| Duplicate final event | Ignore previously committed sequence |
| Network failure | Mark interrupted; retain committed text if possible |
| Database unavailable | Report unsaved/failure; do not show completed |
| Concurrent edit | Version conflict; reload or reconcile |
| Expired session | Explain loss of access and establish new session |
| Capacity exceeded | Explicit retryable error, no unbounded queue |

## 9. Implementation roadmap
Phase 1: repository, Docker, database migrations, provider interface, local inference benchmark. Exit: actual mixed-language transcription works locally.

Phase 2: WebSocket protocol, AudioWorklet, VAD, stabilization, stop/flush and persistence. Exit: visible partials before stop and reliable completion.

Phase 3: history CRUD, ownership, validation and frontend polish. Exit: full end-to-end workflow and isolation tests pass.

Phase 4: automated tests, CI, cloud deployment, performance evaluation and documentation. Exit: public demo verified; known limitations documented.

Phase 5: add P1/P2 only if time and hosting resources permit. Prefer reliable MVP over feature count.

## 10. Suggested pull request workflow
Use genuine feature branches and reviewed or self-reviewed PRs: foundation/database; streaming/provider; live frontend; history/security; tests/deployment/docs. These are suggested future PRs, not existing links. Keep commits meaningful and do not fabricate contribution history.

## 11. Release checklist
- [ ] Real-time microphone transcription works before stop.
- [ ] Hindi-English code-switching evaluated with actual samples.
- [ ] Self-hosted model running in deployment.
- [ ] PostgreSQL CRUD and persistence verified.
- [ ] Ownership, privacy and resource controls tested.
- [ ] Error states and stop/flush behavior verified.
- [ ] Public HTTPS/WSS demo accessible.
- [ ] README, setup, architecture, API and limitations documented.
- [ ] GitHub repository and deployment URL ready.
- [ ] Latest resume and truthful answers to seven hiring questions ready for separate email.
