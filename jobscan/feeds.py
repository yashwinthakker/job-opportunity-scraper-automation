from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from jobscan.models import NewsItem

ATOM = "{http://www.w3.org/2005/Atom}"


def _iso(raw: str | None) -> str | None:
    if not raw:
        return None
    raw = raw.strip()
    try:
        dt = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _text(el, tag) -> str:
    found = el.find(tag)
    return (found.text or "").strip() if found is not None and found.text else ""


def parse_feed(xml: str, source: str) -> list[NewsItem]:
    root = ET.fromstring(xml.strip().encode("utf-8"))
    items = []
    for item in root.iter("item"):
        items.append(NewsItem(_text(item, "title"), _text(item, "link"), source, _iso(_text(item, "pubDate"))))
    for entry in root.iter(f"{ATOM}entry"):
        link = entry.find(f"{ATOM}link")
        href = link.get("href", "") if link is not None else ""
        when = _text(entry, f"{ATOM}updated") or _text(entry, f"{ATOM}published")
        items.append(NewsItem(_text(entry, f"{ATOM}title"), href, source, _iso(when)))
    return items


def recent(items: list[NewsItem], now: datetime, hours: int = 36) -> list[NewsItem]:
    cutoff = now - timedelta(hours=hours)
    return [i for i in items if i.published is None or datetime.fromisoformat(i.published) >= cutoff]
