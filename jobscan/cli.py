from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from jobscan.ats import detect_ats, fetch_ats
from jobscan.ats.workday import fetch_workday
from jobscan.browser import capture_page
from jobscan.digest import JudgementError, load_judgements, render_digest, render_failure
from jobscan.feeds import parse_feed, recent
from jobscan.http import Http
from jobscan.merge import select_new
from jobscan.models import Job, NewsItem, RunHealth
from jobscan.sheet import parse_sheet_export, to_sheet_rows
from jobscan.state import load_seen, mark_seen, save_seen

LONDON = ZoneInfo("Europe/London")


def _now(raw: str | None) -> datetime:
    return datetime.fromisoformat(raw) if raw else datetime.now(LONDON)


def _read_json(path, default):
    p = Path(path) if path else None
    if p is None or not p.exists():
        return default
    return json.loads(p.read_text() or "null") or default


def _write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False))


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "company"


def _short(e: Exception) -> str:
    text = str(e) or type(e).__name__
    return text.splitlines()[0][:160]


def cmd_fetch(args, http, capture) -> int:
    try:
        config = parse_sheet_export(Path(args.sheet))
    except Exception as e:  # unreadable export stops the run; the runbook reports it
        print(f"cannot read Sheet export {args.sheet}: {_short(e)}")
        return 2
    out = Path(args.out)
    health = RunHealth()
    jobs: list[Job] = []
    for company in config.companies:
        health.companies_checked += 1
        try:
            ref = detect_ats(company.careers_url)
            if ref is None:
                capture(company.name, company.careers_url, out / "pages" / f"{_slug(company.name)}.json")
            elif ref.kind == "workday":
                found, note = fetch_workday(ref, company.name, http)
                jobs += found
                if note:
                    health.truncated.append(note)
            else:
                jobs += fetch_ats(ref, company.name, http)
        except Exception as e:  # one broken source never stops the others
            health.failures.append((company.name, _short(e)))
    news: list[NewsItem] = []
    now = _now(args.run_at)
    feeds = Path(args.feeds)
    for line in feeds.read_text().splitlines() if feeds.exists() else []:
        line = line.strip()
        if not line or line.startswith("#") or "|" not in line:
            continue
        name, url = (part.strip() for part in line.split("|", 1))
        try:
            news += recent(parse_feed(http.get_text(url), name), now)
            health.feeds_read += 1
        except Exception as e:
            health.failures.append((name, _short(e)))
    _write_json(out / "ats_jobs.json", [j.to_dict() for j in jobs])
    _write_json(out / "news.json", [n.to_dict() for n in news])
    _write_json(out / "health.json", health.to_dict())
    print(json.dumps({"companies_checked": health.companies_checked, "jobs": len(jobs),
                      "news": len(news), "failures": len(health.failures)}))
    return 0


def cmd_merge(args) -> int:
    config = parse_sheet_export(Path(args.sheet))
    jobs: list[Job] = []
    for path in args.jobs:
        if not Path(path).exists():
            print(f"note: {path} not found, treated as empty", file=sys.stderr)
            continue
        jobs += [Job.from_dict(d) for d in _read_json(path, [])]
    new, counts = select_new(jobs, config, load_seen(Path(args.state)))
    _write_json(Path(args.out), new)
    print(json.dumps(counts))
    return 0


def cmd_digest(args) -> int:
    new = _read_json(args.new, [])
    try:
        judged = load_judgements(new, _read_json(args.judged, []))
    except JudgementError as e:
        print(f"judgements rejected:\n{e}")
        return 3
    seen = load_seen(Path(args.state)) if args.state else {}
    watching = [n for n in (NewsItem.from_dict(d) for d in _read_json(args.watching, []))
                if f"news:{n.url}" not in seen]
    health = RunHealth.from_dict(_read_json(args.health, {}))
    health.emails_read = args.emails_read
    run_at = _now(args.run_at)
    subject, body = render_digest(judged, watching, health, run_at)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "digest.txt").write_text(f"{subject}\n\n{body}")
    _write_json(out / "sheet_rows.json", to_sheet_rows(judged, run_at.date()))
    print(subject)
    return 0


def cmd_commit_state(args) -> int:
    state = Path(args.state)
    seen = load_seen(state)
    entries = list(_read_json(args.new, []))
    entries += [{"keys": [f"news:{n['url']}"]} for n in _read_json(args.watching, []) if n.get("url")]
    today = date.fromisoformat(args.today) if args.today else datetime.now(LONDON).date()
    updated = mark_seen(seen, entries, today)
    save_seen(state, updated)
    print(f"{len(updated) - len(seen)} keys added")
    return 0


def cmd_fail(args) -> int:
    health = RunHealth.from_dict(_read_json(args.health, {})) if args.health and Path(args.health).exists() else None
    subject, body = render_failure(args.step, args.error, _now(args.run_at), health)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "digest.txt").write_text(f"{subject}\n\n{body}")
    print(subject)
    return 0


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m jobscan")
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--sheet", required=True)
    f.add_argument("--out", default="run")
    f.add_argument("--feeds", default="config/feeds.txt")
    f.add_argument("--run-at")
    m = sub.add_parser("merge")
    m.add_argument("--sheet", required=True)
    m.add_argument("--state", default="state/seen.json")
    m.add_argument("--jobs", nargs="+", required=True)
    m.add_argument("--out", default="run/new_jobs.json")
    d = sub.add_parser("digest")
    d.add_argument("--new", default="run/new_jobs.json")
    d.add_argument("--judged", default="run/judged.json")
    d.add_argument("--watching", default="run/watching.json")
    d.add_argument("--health", default="run/health.json")
    d.add_argument("--emails-read", type=int, default=0)
    d.add_argument("--state")
    d.add_argument("--out", default="run")
    d.add_argument("--run-at")
    c = sub.add_parser("commit-state")
    c.add_argument("--new", default="run/new_jobs.json")
    c.add_argument("--watching")
    c.add_argument("--state", default="state/seen.json")
    c.add_argument("--today")
    x = sub.add_parser("fail")
    x.add_argument("--step", required=True)
    x.add_argument("--error", required=True)
    x.add_argument("--out", default="run")
    x.add_argument("--health")
    x.add_argument("--run-at")
    return p


def main(argv: list[str] | None = None, http: Http | None = None, capture=capture_page) -> int:
    args = _parser().parse_args(argv)
    if args.command == "fetch":
        return cmd_fetch(args, http or Http(), capture)
    return {"merge": cmd_merge, "digest": cmd_digest, "commit-state": cmd_commit_state,
            "fail": cmd_fail}[args.command](args)
