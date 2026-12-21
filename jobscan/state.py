from __future__ import annotations

import json
from datetime import date
from pathlib import Path


def load_seen(path: Path) -> dict[str, str]:
    path = Path(path)
    if not path.exists():
        return {}
    return json.loads(path.read_text() or "{}")


def save_seen(path: Path, seen: dict[str, str]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(seen, sort_keys=True, indent=0, ensure_ascii=False) + "\n")


def mark_seen(seen: dict[str, str], entries: list[dict], today: date) -> dict[str, str]:
    updated = dict(seen)
    for entry in entries:
        for key in entry.get("keys", []):
            updated.setdefault(key, today.isoformat())
    return updated
