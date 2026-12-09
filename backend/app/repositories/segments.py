from uuid import UUID
from sqlalchemy import update
from sqlalchemy.dialects.postgresql import insert
from app.db import Segment, Transcript, sessions


async def commit_segment(
    owner: UUID, record_id: UUID, sequence: int, event: dict
) -> None:
    """Atomically add a segment and update effective recording progress once."""
    async with sessions.begin() as db:
        stmt = (
            insert(Segment)
            .values(
                transcription_id=record_id,
                sequence=sequence,
                text=event["text"],
                start_ms=event["start_ms"],
                end_ms=event["end_ms"],
            )
            .on_conflict_do_nothing(index_elements=["transcription_id", "sequence"])
            .returning(Segment.id)
        )
        if await db.scalar(stmt) is None:
            return
        update_result = await db.execute(
            update(Transcript)
            .where(
                Transcript.owner_id == owner,
                Transcript.id == record_id,
                Transcript.status == "recording",
            )
            .values(
                original_content=Transcript.original_content
                + (" " if sequence > 1 else "")
                + event["text"],
                duration_ms=event["end_ms"],
            )
        )
        if update_result.rowcount != 1:
            raise ValueError("Inactive recording")
