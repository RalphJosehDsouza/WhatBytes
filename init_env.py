"""Generate local Docker Compose settings without replacing existing credentials."""
from pathlib import Path
from secrets import token_urlsafe

root = Path(__file__).resolve().parent
target = root / ".env"
if target.exists():
    print("Keeping existing .env")
else:
    template = (root / ".env.example").read_text(encoding="utf-8")
    with target.open("x", encoding="utf-8") as output:
        for line in template.splitlines():
            if line.endswith("="):
                line += token_urlsafe(48)
            print(line, file=output)
    print("Created .env")
