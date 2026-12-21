import json
from pathlib import Path

import pytest

from jobscan.browser import CaptureError
from jobscan.cli import main
from jobscan.sheet import build_seed_workbook
from tests.conftest import FIXTURES, FakeHttp, fixture_json

GH = "https://boards-api.greenhouse.io/v1/boards/acme/jobs"
FEED = "https://feeds.example/rss"
RUN_AT = "2026-12-21T08:00:00+00:00"


def make_sheet(tmp_path, companies):
    csv = tmp_path / "companies.csv"
    csv.write_text("name,careers_url,track,geography,priority,active\n" +
                   "".join(f"{n},{u},operator,London,1,Y\n" for n, u in companies))
    (tmp_path / "roles.csv").write_text("role\nAssociate\n")
    (tmp_path / "never.csv").write_text("entry\n")
    out = tmp_path / "sheet.xlsx"
    build_seed_workbook(csv, tmp_path / "roles.csv", tmp_path / "never.csv", out)
    return out


def failing_capture(company, url, out_path, **kw):
    raise CaptureError(company, "open failed")


def ok_capture(company, url, out_path, **kw):
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps({"company": company, "url": url, "text": "", "links": []}))


def run_fetch(tmp_path, companies, http, capture, feeds_text=""):
    feeds = tmp_path / "feeds.txt"
    feeds.write_text(feeds_text)
    out = tmp_path / "run"
    rc = main(["fetch", "--sheet", str(make_sheet(tmp_path, companies)), "--out", str(out),
               "--feeds", str(feeds), "--run-at", RUN_AT], http=http, capture=capture)
    return rc, out


def test_fetch_continues_after_company_failure(tmp_path):
    http = FakeHttp({GH: fixture_json("ats/greenhouse.json")})
    rc, out = run_fetch(tmp_path, [("Acme", "https://boards.greenhouse.io/acme"),
                                   ("Bad", "https://jobs.lever.co/bad"),
                                   ("Custom", "https://example.com/careers")], http, failing_capture)
    health = json.loads((out / "health.json").read_text())
    assert rc == 0 and health["companies_checked"] == 3
    assert [f[0] for f in health["failures"]] == ["Bad", "Custom"]
    assert len(json.loads((out / "ats_jobs.json").read_text())) == 2


def test_fetch_writes_browser_pages_and_feeds(tmp_path):
    http = FakeHttp({FEED: (FIXTURES / "feeds" / "rss.xml").read_text()})
    rc, out = run_fetch(tmp_path, [("McKinsey & Co", "https://example.com/careers")], http, ok_capture,
                        feeds_text="# comment\nSifted|" + FEED + "\nDead|https://dead.example/rss\n")
    health = json.loads((out / "health.json").read_text())
    assert (out / "pages" / "mckinsey-co.json").exists()
    assert health["feeds_read"] == 1 and health["failures"][0][0] == "Dead"
    assert [n["source"] for n in json.loads((out / "news.json").read_text())] == ["Sifted", "Sifted"]


def test_fetch_unreadable_sheet(tmp_path, capsys):
    bad = tmp_path / "sheet.xlsx"
    bad.write_text("not a workbook")
    assert main(["fetch", "--sheet", str(bad), "--out", str(tmp_path / "run")], http=FakeHttp()) == 2


def write(path, data):
    path.write_text(json.dumps(data))
    return str(path)


def test_digest_rejects_missing_or_invalid_judgements(tmp_path, capsys):
    new = [{"key": k, "keys": [k], "region": "London", "company": "A", "title": "T", "location": "London",
            "url": "https://x/" + k, "source": "careers:lever"} for k in ("a", "b")]
    judged = [{"key": "a", "fit_score": 11, "track": "operator", "cv": "Kernel", "reason": "x", "pay": ""}]
    out = tmp_path / "run"
    rc = main(["digest", "--new", write(tmp_path / "new.json", new), "--judged", write(tmp_path / "j.json", judged),
               "--health", write(tmp_path / "h.json", {}), "--out", str(out), "--run-at", RUN_AT])
    printed = capsys.readouterr().out
    assert rc == 3 and "missing judgement: b" in printed and "fit_score" in printed
    assert not (out / "digest.txt").exists()


def test_end_to_end_offline(tmp_path, capsys):
    http = FakeHttp({GH: fixture_json("ats/greenhouse.json"), FEED: (FIXTURES / "feeds" / "rss.xml").read_text()})
    rc, run = run_fetch(tmp_path, [("Acme", "https://boards.greenhouse.io/acme")], http, ok_capture,
                        feeds_text="Sifted|" + FEED + "\n")
    assert rc == 0
    state = tmp_path / "seen.json"
    sheet = tmp_path / "sheet.xlsx"
    merge_args = ["merge", "--sheet", str(sheet), "--state", str(state), "--jobs", str(run / "ats_jobs.json"),
                  str(run / "missing_extracted.json"), "--out", str(run / "new_jobs.json")]
    assert main(merge_args) == 0
    new = json.loads((run / "new_jobs.json").read_text())
    assert [e["title"] for e in new] == ["Chief of Staff"]
    judged = [{"key": new[0]["key"], "fit_score": 9, "track": "operator", "cv": "Kernel",
               "reason": "CEO-facing", "pay": "", "visa_tag": ""}]
    watching = [{"title": "X raises $40M", "url": "https://sifted.eu/articles/x-raises", "source": "Sifted",
                 "note": "X raised $40M (London)"}]
    digest_args = ["digest", "--new", str(run / "new_jobs.json"), "--judged", write(run / "judged.json", judged),
                   "--watching", write(run / "watching.json", watching), "--health", str(run / "health.json"),
                   "--emails-read", "4", "--state", str(state), "--out", str(run), "--run-at", RUN_AT]
    assert main(digest_args) == 0
    digest = (run / "digest.txt").read_text()
    assert digest.startswith("Job scan — Mon 21 Dec, 08:00 — 1 strong, 0 possible (1 new jobs logged)\n\n")
    assert "4 alert emails read; 1 news feeds read" in digest and "X raised $40M (London)" in digest
    assert len(json.loads((run / "sheet_rows.json").read_text())) == 1
    assert main(["commit-state", "--new", str(run / "new_jobs.json"), "--watching", str(run / "watching.json"),
                 "--state", str(state), "--today", "2026-12-21"]) == 0
    assert "news:https://sifted.eu/articles/x-raises" in json.loads(state.read_text())
    capsys.readouterr()
    assert main(merge_args) == 0
    assert json.loads(capsys.readouterr().out)["new"] == 0
    write(run / "judged.json", [])
    assert main(digest_args) == 0
    assert "WORTH WATCHING\n(none today)" in (run / "digest.txt").read_text()


def test_fail_command(tmp_path):
    out = tmp_path / "run"
    assert main(["fail", "--step", "fetch", "--error", "boom", "--out", str(out), "--run-at", RUN_AT]) == 0
    assert (out / "digest.txt").read_text().startswith("Job scan FAILED — Mon 21 Dec, 08:00 — fetch\n\nboom")
