import hashlib
import hmac
import os
import uuid
from datetime import datetime, timezone
from time import monotonic
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy import select
from app.db import Owner, sessions

secret = os.environ["SESSION_SECRET"]
if len(secret) < 32:
    raise RuntimeError("Configure a strong SESSION_SECRET of at least 32 characters")
signer = URLSafeTimedSerializer(secret, salt="vox-session")
origins = set(os.environ["ALLOWED_ORIGINS"].split(","))
lifetime = 86400 * int(os.getenv("SESSION_DAYS", "7"))


def csrf(owner):
    return hmac.new(
        secret.encode(), f"csrf/{owner}".encode(), hashlib.sha256
    ).hexdigest()


async def identity(conn):
    try:
        owner_id = uuid.UUID(
            signer.loads(conn.cookies.get("vox_session", ""), max_age=lifetime)
        )
    except (BadSignature, ValueError, TypeError):
        return None
    async with sessions() as db:
        return await db.scalar(
            select(Owner.id).where(
                Owner.id == owner_id, Owner.expires_at > datetime.now(timezone.utc)
            )
        )


class Limits:
    def __init__(self):
        self.entries = {}

    def allow(self, key, count, seconds):
        now = monotonic()
        used, until = self.entries.get(key, (0, now))
        if until <= now:
            used, until = 0, now + seconds
        if used >= count:
            return False
        if len(self.entries) >= 10000 and key not in self.entries:
            self.entries = {k: v for k, v in self.entries.items() if v[1] > now}
            if len(self.entries) >= 10000:
                return False
        self.entries[key] = used + 1, until
        return True


limits = Limits()
