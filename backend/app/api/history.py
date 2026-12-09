import os
import uuid
from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from app.db import Owner, Segment, Transcript, sessions
from app.security import csrf, identity, lifetime, limits, origins, signer
import hmac

router = APIRouter(prefix="/api/v1")


@router.post("/session")
async def session(request: Request, response: Response):
    if request.headers.get("origin") not in origins:
        raise HTTPException(403, "Unexpected origin")
    owner = await identity(request)
    if not owner:
        owner = uuid.uuid4()
        async with sessions.begin() as db:
            db.add(
                Owner(
                    id=owner,
                    expires_at=datetime.now(timezone.utc) + timedelta(seconds=lifetime),
                )
            )
        response.set_cookie(
            "vox_session",
            signer.dumps(str(owner)),
            httponly=True,
            secure=os.getenv("COOKIE_SECURE", "true") == "true",
            samesite="none" if os.getenv("COOKIE_SECURE", "true") == "true" else "lax",
            max_age=lifetime,
        )
    return {"csrf": csrf(owner), "retention_days": lifetime // 86400}


async def authorize(request: Request):
    owner = await identity(request)
    if not owner:
        raise HTTPException(401, "Session expired")
    if not limits.allow(("api", owner), 60, 60):
        raise HTTPException(429, "Too many requests")
    if request.method != "GET" and (
        request.headers.get("origin") not in origins
        or not hmac.compare_digest(
            request.headers.get("x-csrf-token", "").encode(), csrf(owner).encode()
        )
    ):
        raise HTTPException(403, "Request verification failed")
    return owner


Owned = Annotated[uuid.UUID, Depends(authorize)]
Title = Annotated[str, Field(min_length=1, max_length=200, pattern=r"\S")]
Content = Annotated[
    str, Field(max_length=int(os.getenv("MAX_CONTENT_CHARS", "100000")))
]


class Create(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    content: Content


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    content: Content | None = None
    version: int = Field(ge=1)


def present(row):
    return dict(
        id=row.id,
        title=row.title,
        content=row.edited_content
        if row.edited_content is not None
        else row.original_content,
        duration_ms=row.duration_ms,
        status=row.status,
        language_hint=row.language_hint,
        model_name=row.model_name,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


async def find(db, owner, id, lock=False):
    query = select(Transcript).where(Transcript.owner_id == owner, Transcript.id == id)
    row = await db.scalar(query.with_for_update() if lock else query)
    if not row:
        raise HTTPException(404, "Transcript not found")
    if lock and row.status == "recording":
        raise HTTPException(409, "Recording is active")
    return row


@router.post("/transcriptions", status_code=201)
async def create(data: Create, owner: Owned):
    async with sessions.begin() as db:
        row = Transcript(
            owner_id=owner,
            title=data.title,
            original_content=data.content,
            status="completed",
        )
        db.add(row)
        await db.flush()
        return present(row)


@router.get("/transcriptions")
async def history(
    owner: Owned,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    q: str = Query("", max_length=200),
    created_on: date | None = None,
    status: Literal["completed", "recording", "failed", "interrupted"] | None = None,
    order: Literal["newest", "oldest"] = "newest",
):
    query = select(Transcript).where(Transcript.owner_id == owner)
    if q:
        query = query.where(
            or_(
                Transcript.title.icontains(q, autoescape=True),
                func.coalesce(
                    Transcript.edited_content, Transcript.original_content
                ).icontains(q, autoescape=True),
            )
        )
    if created_on:
        start = datetime.combine(created_on, time.min, tzinfo=timezone.utc)
        query = query.where(
            Transcript.created_at >= start,
            Transcript.created_at
            <= datetime.combine(created_on, time.max, tzinfo=timezone.utc),
        )
    if status:
        query = query.where(Transcript.status == status)
    query = query.order_by(
        Transcript.created_at.desc() if order == "newest" else Transcript.created_at,
        Transcript.id,
    )
    async with sessions() as db:
        return [
            present(row) for row in await db.scalars(query.offset(offset).limit(limit))
        ]


@router.get("/transcriptions/{id}")
async def details(id: uuid.UUID, owner: Owned):
    async with sessions() as db:
        return present(await find(db, owner, id))


@router.patch("/transcriptions/{id}")
async def edit(id: uuid.UUID, data: Edit, owner: Owned):
    async with sessions.begin() as db:
        row = await find(db, owner, id, True)
        if data.version != row.version:
            raise HTTPException(409, "Transcript changed. Reload before editing.")
        if data.title is None and data.content is None:
            raise HTTPException(422, "Supply a title or content")
        if data.title is not None:
            row.title = data.title
        if data.content is not None:
            row.edited_content = data.content
        row.version += 1
        await db.flush()
        await db.refresh(row)
        return present(row)


@router.delete("/transcriptions/{id}", status_code=204)
async def remove(id: uuid.UUID, owner: Owned):
    async with sessions.begin() as db:
        await db.delete(await find(db, owner, id, True))


@router.get("/transcriptions/{id}/export")
async def export(
    id: uuid.UUID, owner: Owned, format: Literal["txt", "json", "srt"] = "txt"
):
    async with sessions() as db:
        row = await find(db, owner, id)
        headers = {"Content-Disposition": f'attachment; filename="{id}.{format}"'}
        if format == "json":
            from fastapi.encoders import jsonable_encoder
            from fastapi.responses import JSONResponse

            return JSONResponse(jsonable_encoder(present(row)), headers=headers)
        if format == "srt":
            segments = await db.scalars(
                select(Segment)
                .where(Segment.transcription_id == row.id)
                .order_by(Segment.sequence)
            )

            def clock(ms):
                minutes, ms = divmod(ms, 60000)
                hours, minutes = divmod(minutes, 60)
                seconds, ms = divmod(ms, 1000)
                return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"

            body = "\n\n".join(
                f"{s.sequence}\n{clock(s.start_ms)} --> {clock(s.end_ms)}\n{s.text}"
                for s in segments
            )
            return Response(body, media_type="application/x-subrip", headers=headers)
        return Response(
            present(row)["content"], media_type="text/plain", headers=headers
        )
