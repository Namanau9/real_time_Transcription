# Deployment

Choose a host with Docker Compose, WebSocket support, persistent disk and enough CPU/RAM for the recognition model. Start evaluation at 4 vCPU and 8 GB RAM. The measured laptop results miss the latency goals. Size from a real benchmark before announcing a public demo.

1. Point a hostname at the host, allow inbound TCP 80/443, and restrict administrative access. Keep the database and model backend off public ports.
2. Follow README.md to configure independent secrets. Set PUBLIC_HOST to the bare hostname, ALLOWED_ORIGINS to its exact HTTPS origin and COOKIE_SECURE=true. Store production secrets using the hosting platform. Keep one API process. For a remote managed database, supply separate runtime and migration URLs and require TLS with trusted certificate verification. The stock Compose migration job targets its local private postgres service.
3. Run `docker compose -f docker-compose.yml -f docker-compose.production.yml up --build -d`. Caddy obtains a certificate and forwards WebSocket upgrades. Named volumes hold model weights, PostgreSQL and certificate state. Frontend also binds to loopback for local administration.
4. Check live and ready through the public hostname. Test cookie Secure/HttpOnly/SameSite, HTTPS redirection, HSTS, no-store, microphone permission and denial. Speak a long mixed utterance, observe provisional text before stop, verify save, reload, edit/export/delete, and retry from a second private browser session.
5. Confirm persistence by saving a synthetic transcript, restarting the API and database with volumes intact, and reading it through the same browser. Test rollback on a staging clone. Use migration privileges only during schema changes.
6. Enable database volume encryption, TLS for remote database access and encrypted backups with a maximum 30-day retention. Restore into isolation and enforce deletions and owner expiry before reopening. Verify restore with a deleted synthetic record. Limit diagnostic logs to 14 days. Alert on sustained overload, database failures and model readiness failure.
7. Enable protected main, review CI findings, and record the verified deployment URL, hardware and measured results in TEST_REPORT.md. Keep operator and backup privileges separate. Rotating SESSION_SECRET invalidates existing anonymous sessions. Plan the associated loss of access before rotating.

The first model download needs outbound access to Hugging Face and temporary disk space. Retain the cache between restarts. The default model revision is pinned. Docker Compose and public TLS were not run on the local Windows host. No hosting account or paid resources were provisioned.


Hosted Linux CI has exercised Compose startup, migrations, real inference, recording, CRUD and restart persistence. The CPU runtime uses pinned Wolfi and Python packages with manylinux wheels. Public HTTPS and the production database recovery procedure still need deployment-side verification. The model cache measured 463.69 MiB on the evaluation host.
