from fastapi import FastAPI
from sqlalchemy import text
from fastapi.responses import JSONResponse
from app.db import engine
from fastapi.middleware.cors import CORSMiddleware
from app.http import install

from app.api.history import router as history
from app.websocket.stream import router as stream
from app.lifecycle import lifespan

app = FastAPI(title="VoxStream AI", lifespan=lifespan)
from app.security import origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(history)
app.include_router(stream)


@app.get("/")
async def root():
    return {"status": "ok", "docs": "/docs", "health": "/api/v1/health/ready"}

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


install(app)
