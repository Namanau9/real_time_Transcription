import asyncio
import logging
import os
from contextlib import asynccontextmanager, suppress
from sqlalchemy import delete, func, update
from app.services.inference import Inference
from app.db import Owner, Transcript, engine, sessions
from app.providers.whisper import Whisper


async def maintain(app):
    while True:
        try:
            async with sessions.begin() as db:
                await db.execute(
                    update(Transcript)
                    .where(Transcript.status == "recording")
                    .values(status="interrupted")
                )

            break
        except Exception:
            logging.error("database_recovery_pending")
            await asyncio.sleep(5)

    async def model():
        while not app.state.model_ready:
            try:
                await asyncio.to_thread(app.state.provider.initialize)
                app.state.model_ready = True
            except Exception:
                logging.error("model_initialization_failed")
                await asyncio.sleep(60)

    task = asyncio.create_task(model())
    try:
        while True:
            try:
                async with sessions.begin() as db:
                    await db.execute(
                        delete(Owner).where(Owner.expires_at <= func.now())
                    )
            except Exception:
                logging.error("retention_cleanup_failed")
            await asyncio.sleep(3600)
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


@asynccontextmanager
async def lifespan(app):
    if os.getenv("STT_PROVIDER", "faster-whisper") != "faster-whisper":
        raise RuntimeError("Unsupported provider")
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("voxstream").setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    app.state.inference = Inference()
    app.state.provider = Whisper()
    app.state.model_ready = False
    job = asyncio.create_task(maintain(app))
    try:
        yield
    finally:
        job.cancel()
        with suppress(asyncio.CancelledError):
            await job
        app.state.provider.close()
        await engine.dispose()
