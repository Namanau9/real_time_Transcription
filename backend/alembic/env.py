import asyncio
from alembic import context
import os
import urllib.parse as _up
_url = os.environ["DATABASE_URL"]
if _url.startswith("postgres://"):
    _url = _url.replace("postgres://", "postgresql+asyncpg://", 1)
elif _url.startswith("postgresql://") and "+asyncpg" not in _url:
    _url = _url.replace("postgresql://", "postgresql+asyncpg://", 1)
_parsed = _up.urlsplit(_url)
_qs = _up.parse_qs(_parsed.query)
_sslmode = _qs.pop("sslmode", [None])[0]
_qs.pop("channel_binding", None)
_clean_qs = _up.urlencode({k: v[0] for k, v in _qs.items()})
_url = _up.urlunsplit((_parsed.scheme, _parsed.netloc, _parsed.path, _clean_qs, _parsed.fragment))
_connect_args = {"ssl": "require"} if _sslmode in ("require", "verify-ca", "verify-full") else {}
from sqlalchemy.ext.asyncio import create_async_engine
engine = create_async_engine(_url, pool_pre_ping=True, connect_args=_connect_args)
from app.db import Base


def migrate(connection):
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def main():
    async with engine.connect() as connection:
        await connection.run_sync(migrate)
    await engine.dispose()


asyncio.run(main())
