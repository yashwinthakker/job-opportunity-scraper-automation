from datetime import date

from jobscan.state import load_seen, mark_seen, save_seen


def test_state_roundtrip(tmp_path):
    seen = mark_seen({}, [{"keys": ["a", "b"]}], date(2026, 12, 21))
    save_seen(tmp_path / "s.json", seen)
    assert load_seen(tmp_path / "s.json") == {"a": "2026-12-21", "b": "2026-12-21"}
    assert load_seen(tmp_path / "missing.json") == {}


def test_mark_seen_keeps_first_date():
    seen = mark_seen({"a": "2026-12-01"}, [{"keys": ["a", "c"]}], date(2026, 12, 21))
    assert seen == {"a": "2026-12-01", "c": "2026-12-21"}
