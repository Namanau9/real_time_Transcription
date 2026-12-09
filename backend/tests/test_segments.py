import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from sqlalchemy import delete, func, select
from app.db import Owner, Segment, Transcript, engine, sessions
from app.repositories.segments import commit_segment


def test_segment_retry_and_expiry_cascade():
    async def verify():
        owner, record = uuid.uuid4(), uuid.uuid4()
        async with sessions.begin() as db:
            db.add(
                Owner(
                    id=owner,
                    expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
                )
            )
            await db.flush()
            db.add(
                Transcript(
                    id=record,
                    owner_id=owner,
                    title="Retention check",
                    status="recording",
                )
            )
        event = dict(text="meeting", start_ms=0, end_ms=500)
        for _ in range(2):
            await commit_segment(owner, record, 1, event)
        async with sessions.begin() as db:
            assert (await db.get(Transcript, record)).original_content == "meeting"
            assert (
                len(
                    list(
                        await db.scalars(
                            select(Segment).where(Segment.transcription_id == record)
                        )
                    )
                )
                == 1
            )
            await db.execute(
                delete(Owner).where(Owner.id == owner, Owner.expires_at <= func.now())
            )
        async with sessions() as db:
            assert await db.get(Transcript, record) is None
            assert (
                await db.scalar(
                    select(Segment.id).where(Segment.transcription_id == record)
                )
                is None
            )
        await engine.dispose()

    asyncio.run(verify())
