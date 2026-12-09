from fastapi import FastAPI
from sqlalchemy import text
from fastapi.responses import JSONResponse
from app.db import engine

app = FastAPI(title="VoxStream AI")

@app.get("/api/v1/health/live")
async def live():
    return {"status": "live"}

@app.get("/api/v1/health/ready")
async def ready():
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT id FROM transcriptions LIMIT 0"))
    except Exception:
        return JSONResponse({"status": "starting"}, status_code=503)
    if not getattr(app.state, "model_ready", False):
        return JSONResponse({"status": "starting"}, status_code=503)
    return {"status": "ready"}
