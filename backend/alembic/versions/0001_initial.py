from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.execute(
        "CREATE TABLE owners (id UUID PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT now(), expires_at TIMESTAMPTZ NOT NULL)"
    )
    op.execute("CREATE INDEX ix_owners_expires_at ON owners(expires_at)")
    op.execute("""CREATE TABLE transcriptions (
        id UUID PRIMARY KEY, owner_id UUID NOT NULL REFERENCES owners ON DELETE CASCADE,
        title VARCHAR(200) NOT NULL, original_content TEXT NOT NULL, edited_content TEXT,
        language_hint TEXT NOT NULL, duration_ms INTEGER NOT NULL CHECK(duration_ms >= 0),
        status TEXT NOT NULL CHECK(status IN ('recording','completed','interrupted','failed')),
        model_name TEXT, version INTEGER NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT now())""")
    op.execute("CREATE INDEX ix_history ON transcriptions(owner_id, created_at DESC)")
    op.execute("""CREATE TABLE transcript_segments (
        id UUID PRIMARY KEY, transcription_id UUID NOT NULL REFERENCES transcriptions ON DELETE CASCADE,
        sequence INTEGER NOT NULL CHECK(sequence > 0), text TEXT NOT NULL,
        start_ms INTEGER NOT NULL CHECK(start_ms >= 0), end_ms INTEGER NOT NULL CHECK(end_ms >= start_ms),
        UNIQUE(transcription_id, sequence))""")


def downgrade():
    for table in ("transcript_segments", "transcriptions", "owners"):
        op.drop_table(table)
