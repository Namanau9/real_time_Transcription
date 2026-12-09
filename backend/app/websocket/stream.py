import asyncio
import json
import os
import uuid
from time import monotonic
from typing import Literal
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy import update
from app.db import Segment, Transcript, sessions
from app.security import identity, limits, origins
from app.services.audio import Window, validate_frame

router = APIRouter()
active = set()
maximum = int(os.getenv("MAX_SESSION_SECONDS", "600"))


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    type: Literal["start"]
    protocol_version: Literal[1]
    channels: Literal[1]
    sample_rate: Literal[16000]
    encoding: Literal["pcm_s16le"]
    language: Literal["auto", "hi", "en"]


async def control(socket):
    msg = await asyncio.wait_for(socket.receive(), 10)
    if len(msg.get("text") or "") > 4096:
        raise ValueError()
    return Start.model_validate_json(msg.get("text") or "")


async def receive_audio(ws, pending, wake):
    total = 0
    deadline = monotonic() + maximum
    credit, previous = 65536, monotonic()
    while True:
        remaining = deadline - monotonic()
        msg = await asyncio.wait_for(ws.receive(), max(0, min(60, remaining)))
        if msg["type"] == "websocket.disconnect":
            raise WebSocketDisconnect()
        frame = msg.get("bytes")
        stop = frame is None
        if stop:
            value = msg.get("text") or ""
            if len(value) > 4096 or json.loads(value) != {"type": "stop"}:
                raise ValueError()
            return
        else:
            validate_frame(frame)
            now = monotonic()
            credit = min(65536, credit + (now - previous) * 65536) - len(frame)
            previous = now
            total += len(frame)
            if credit < 0 or total > maximum * 32000:
                raise BufferError()
            if len(pending) + len(frame) > 768000:
                raise BufferError()
            pending.extend(frame)
            wake.set()


async def record(ws, owner, record_id, start):
    window = Window()
    sequence = revision = total = 0
    pending = bytearray()
    wake = asyncio.Event()
    reader = asyncio.create_task(receive_audio(ws, pending, wake))
    reader.add_done_callback(lambda _: wake.set())
    language = None if start.language == "auto" else start.language
    try:
        while True:
            await wake.wait()
            if reader.done():
                reader.result()
            size = min(len(pending), 128000)
            for pos in range(0, size, 8000):
                window.append(bytes(pending[pos : min(pos + 8000, size)]))
            del pending[:size]
            total += size
            stop = reader.done() and not pending
            if not pending:
                wake.clear()
            events = []
            if stop or window.fresh >= 32000:
                events = await asyncio.to_thread(
                    window.decode, ws.app.state.provider, language, stop
                )
            for event in events:
                if event["type"] == "final":
                    sequence += 1
                    event["sequence"] = sequence
                    async with sessions.begin() as db:
                        db.add(
                            Segment(
                                transcription_id=record_id,
                                **{k: v for k, v in event.items() if k != "type"},
                            )
                        )
                        await db.execute(
                            update(Transcript)
                            .where(
                                Transcript.id == record_id, Transcript.owner_id == owner
                            )
                            .values(
                                original_content=Transcript.original_content
                                + (" " if sequence > 1 else "")
                                + event["text"],
                                duration_ms=event["end_ms"],
                            )
                        )
                else:
                    revision += 1
                    event["revision"] = revision
                await ws.send_json(event)
            if stop:
                async with sessions.begin() as db:
                    await db.execute(
                        update(Transcript)
                        .where(Transcript.id == record_id, Transcript.owner_id == owner)
                        .values(status="completed", duration_ms=total // 32)
                    )
                await ws.send_json(
                    dict(
                        type="completed",
                        transcription_id=str(record_id),
                        status="completed",
                    )
                )
                return

    finally:
        reader.cancel()
        await asyncio.gather(reader, return_exceptions=True)


@router.websocket("/ws/transcribe")
async def stream(ws: WebSocket):
    if ws.headers.get("origin") not in origins or not limits.allow(
        ("ws-ip", ws.client.host), 40, 3600
    ):
        return await ws.close(1008)
    owner = await identity(ws)
    if not owner:
        return await ws.close(1008)
    await ws.accept()
    if (
        not ws.app.state.model_ready
        or owner in active
        or len(active) >= int(os.getenv("MAX_CONCURRENT_SESSIONS", "1"))
    ):
        await ws.send_json(
            dict(
                type="error",
                code="OVERLOADED",
                message="Speech engine is starting or busy. Try again shortly.",
                retryable=True,
            )
        )
        return await ws.close(1013)
    if not limits.allow(("starts", owner), 10, 3600):
        return await ws.close(1008)
    active.add(owner)
    status = "interrupted"
    record_id = uuid.uuid4()
    try:
        start = await control(ws)
        async with sessions.begin() as db:
            db.add(
                Transcript(
                    id=record_id,
                    owner_id=owner,
                    title="Studio recording",
                    status="recording",
                    language_hint=start.language,
                    model_name=os.getenv("WHISPER_MODEL", "small"),
                )
            )
        await ws.send_json(
            dict(
                type="ready",
                session_id=str(uuid.uuid4()),
                transcription_id=str(record_id),
            )
        )
        await record(ws, owner, record_id, start)
        status = "completed"
        await ws.close()
    except WebSocketDisconnect:
        pass
    except (ValueError, ValidationError, TimeoutError, BufferError):
        await ws.send_json(
            dict(
                type="error",
                code="STREAM_LIMIT",
                message="Invalid stream or recording limit reached.",
                retryable=False,
            )
        )
        await ws.close(1008)
    except Exception:
        status = "failed"
        await ws.send_json(
            dict(
                type="error",
                code="STREAM_FAILURE",
                message="Recording interrupted. Check saved history.",
                retryable=True,
            )
        )
        await ws.close(1011)
    finally:
        active.discard(owner)
        if status != "completed":
            async with sessions.begin() as db:
                await db.execute(
                    update(Transcript)
                    .where(
                        Transcript.id == record_id,
                        Transcript.status == "recording",
                        Transcript.owner_id == owner,
                    )
                    .values(status=status)
                )
