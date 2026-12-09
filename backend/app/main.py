from fastapi import FastAPI
from sqlalchemy import text
from fastapi.responses import JSONResponse
from app.db import engine

from app.api.history import router as history
from app.websocket.stream import router as stream
from app.lifecycle import lifespan

app = FastAPI(title="VoxStream AI", lifespan=lifespan)
app.include_router(history)
app.include_router(stream)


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


from app.http import install

install(app)
