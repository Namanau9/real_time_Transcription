import os
import uuid
from datetime import datetime
from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

_url = os.environ["DATABASE_URL"]
if _url.startswith("postgres://"):
    _url = _url.replace("postgres://", "postgresql+asyncpg://", 1)
elif _url.startswith("postgresql://") and "+asyncpg" not in _url:
    _url = _url.replace("postgresql://", "postgresql+asyncpg://", 1)
# asyncpg doesn't accept sslmode; strip it and enable SSL via connect_args
import urllib.parse as _up
_parsed = _up.urlsplit(_url)
_qs = _up.parse_qs(_parsed.query)
_sslmode = _qs.pop("sslmode", [None])[0]
_qs.pop("channel_binding", None)
_clean_qs = _up.urlencode({k: v[0] for k, v in _qs.items()})
_url = _up.urlunsplit((_parsed.scheme, _parsed.netloc, _parsed.path, _clean_qs, _parsed.fragment))
_connect_args = {"ssl": "require"} if _sslmode in ("require", "verify-ca", "verify-full") else {}
engine = create_async_engine(_url, pool_pre_ping=True, connect_args=_connect_args)
sessions = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class Owner(Base):
    __tablename__ = "owners"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), index=True)


class Transcript(Base):
    __tablename__ = "transcriptions"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("owners.id", ondelete="CASCADE")
    )
    title: Mapped[str] = mapped_column(String(200))
    original_content: Mapped[str] = mapped_column(Text, default="")
    edited_content: Mapped[str | None] = mapped_column(Text)
    language_hint: Mapped[str] = mapped_column(default="auto")
    duration_ms: Mapped[int] = mapped_column(default=0)
    status: Mapped[str]
    model_name: Mapped[str | None]
    version: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    __table_args__ = (
        CheckConstraint("duration_ms >= 0"),
        CheckConstraint("status IN ('recording','completed','interrupted','failed')"),
        Index("ix_history", owner_id, created_at.desc()),
    )


class Segment(Base):
    __tablename__ = "transcript_segments"
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    transcription_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("transcriptions.id", ondelete="CASCADE")
    )
    sequence: Mapped[int]
    text: Mapped[str] = mapped_column(Text)
    start_ms: Mapped[int]
    end_ms: Mapped[int]
    __table_args__ = (
        UniqueConstraint("transcription_id", "sequence"),
        CheckConstraint("start_ms >= 0 AND end_ms >= start_ms AND sequence > 0"),
    )
