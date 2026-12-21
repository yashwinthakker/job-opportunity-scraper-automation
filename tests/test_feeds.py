from datetime import datetime, timedelta, timezone
from pathlib import Path

from jobscan.feeds import parse_feed, recent
from jobscan.models import NewsItem

FEEDS = Path(__file__).parent / "fixtures" / "feeds"


def test_parse_rss():
    items = parse_feed((FEEDS / "rss.xml").read_text(), "Sifted")
    assert items[0] == NewsItem("X raises $40M", "https://sifted.eu/articles/x-raises", "Sifted",
                                "2026-12-20T07:00:00+00:00")
    assert items[1].published is None


def test_parse_atom():
    item = parse_feed((FEEDS / "atom.xml").read_text(), "Zawya")[0]
    assert (item.url, item.published) == ("https://example.com/a", "2026-12-20T06:30:00+00:00")


def test_recent_window():
    now = datetime(2026, 12, 21, 8, tzinfo=timezone.utc)
    fresh = NewsItem("a", "u1", "s", (now - timedelta(hours=10)).isoformat())
    old = NewsItem("b", "u2", "s", (now - timedelta(hours=50)).isoformat())
    undated = NewsItem("c", "u3", "s", None)
    assert recent([fresh, old, undated], now) == [fresh, undated]
