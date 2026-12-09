#!/bin/sh
cd /app
python -m alembic upgrade head
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --ws-max-size 8192 --ws-max-queue 16 --no-access-log --no-proxy-headers