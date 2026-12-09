"""Create a local-only Compose .env with separate generated credentials."""
import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = root / ".env"
runtime = secrets.token_hex(32)
values = {
    "POSTGRES_PASSWORD": secrets.token_hex(32),
    "RUNTIME_PASSWORD": runtime,
    "SESSION_SECRET": secrets.token_hex(32),
    "DATABASE_URL": f"postgresql+asyncpg://vox_runtime:{runtime}@db/vox",
}
lines = []
for line in (root / ".env.example").read_text(encoding="utf-8").splitlines():
    key, separator, _ = line.partition("=")
    lines.append(f"{key}={values[key]}" if separator and key in values else line)

try:
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
except FileExistsError:
    print("Using the existing .env file.")
else:
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
        output.write("\n".join(lines) + "\n")
    print("Created .env for http://localhost:8080.")

