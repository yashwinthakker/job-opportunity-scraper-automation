from __future__ import annotations

import csv
import re
from datetime import date
from pathlib import Path

import openpyxl
from openpyxl.styles import Font

from jobscan.keys import dedupe_keys
from jobscan.models import Company, Job, JudgedJob, SheetConfig
from jobscan.regions import classify_region

TABS = ["Companies", "Roles & keywords", "Never show me", "Jobs found"]
COMPANY_HEADERS = ["Name", "Careers URL", "Track", "Geography", "Priority", "Active"]
JOBS_HEADERS = ["Date found", "Company", "Title", "Location", "Track", "CV", "Fit score", "Reason", "Pay",
                "Source", "Link", "Status"]


def _norm(header) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(header or "").strip().lower()).strip("_")


def _read_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _tab(wb, title: str, headers: list[str], rows: list[list]) -> None:
    ws = wb.create_sheet(title)
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.freeze_panes = "A2"
    for row in rows:
        ws.append(row)


def build_seed_workbook(companies_csv: Path, roles_csv: Path, never_csv: Path, out_xlsx: Path) -> None:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    companies = [[r["name"], r["careers_url"], r["track"], r["geography"], int(r["priority"]), r["active"]]
                 for r in _read_csv(companies_csv)]
    _tab(wb, "Companies", COMPANY_HEADERS, companies)
    _tab(wb, "Roles & keywords", ["Role"], [[r["role"]] for r in _read_csv(roles_csv)])
    _tab(wb, "Never show me", ["Entry"], [[r["entry"]] for r in _read_csv(never_csv)])
    _tab(wb, "Jobs found", JOBS_HEADERS, [])
    Path(out_xlsx).parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_xlsx)


def _records(ws) -> list[dict]:
    rows = ws.iter_rows(values_only=True)
    headers = [_norm(h) for h in next(rows, [])]
    out = []
    for row in rows:
        rec = {h: ("" if v is None else str(v).strip()) for h, v in zip(headers, row) if h}
        if any(rec.values()):
            out.append(rec)
    return out


def _first_column(ws) -> list[str]:
    return [r[0] for r in (list(rec.values()) for rec in _records(ws)) if r and r[0]]


def _priority(raw: str) -> int:
    try:
        return int(float(raw))
    except ValueError:
        return 3


def parse_sheet_export(xlsx_path: Path) -> SheetConfig:
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    companies = []
    for rec in _records(wb["Companies"]):
        name, url = rec.get("name", ""), rec.get("careers_url", "")
        active = rec.get("active", "").lower() in ("", "y", "yes", "true", "1")
        if name and url and active:
            companies.append(Company(name, url, rec.get("track", ""), rec.get("geography", ""),
                                     _priority(rec.get("priority", "")), True))
    known_links, known_keys = set(), set()
    for rec in _records(wb["Jobs found"]):
        if rec.get("link"):
            known_links.add(rec["link"])
        job = Job(company=rec.get("company", ""), title=rec.get("title", ""), location=rec.get("location", ""),
                  url=rec.get("link", ""), source=rec.get("source", ""))
        region = classify_region(job.location) or "Unknown"
        known_keys |= dedupe_keys(job, region)
    return SheetConfig(companies=companies, roles=_first_column(wb["Roles & keywords"]),
                       never=_first_column(wb["Never show me"]), known_links=known_links, known_keys=known_keys)


def to_sheet_rows(judged: list[JudgedJob], run_date: date) -> list[list[str]]:
    rows = []
    for j in sorted(judged, key=lambda x: -x.fit_score):
        reason = f"[{j.visa_tag}] {j.reason}" if j.visa_tag else j.reason
        rows.append([run_date.isoformat(), j.job.company, j.job.title, j.job.location, j.track.capitalize(),
                     j.cv, str(j.fit_score), reason, j.pay, j.job.source, j.job.url, "new"])
    return rows
