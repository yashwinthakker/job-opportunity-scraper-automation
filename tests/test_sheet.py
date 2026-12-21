import csv
from datetime import date
from pathlib import Path

import openpyxl

from jobscan.models import Job, JudgedJob
from jobscan.sheet import JOBS_HEADERS, build_seed_workbook, parse_sheet_export, to_sheet_rows

SEED = Path(__file__).parent.parent / "config" / "seed"


def jj(score, visa="", track="operator"):
    job = Job(company="Acme", title=f"Role {score}", location="London", url=f"https://a/{score}", source="careers:lever")
    return JudgedJob(job=job, region="London", fit_score=score, track=track, cv="Kernel",
                     reason="fits", pay="pay not listed", visa_tag=visa)


def test_seed_roundtrip(tmp_path):
    out = tmp_path / "s.xlsx"
    build_seed_workbook(SEED / "companies.csv", SEED / "roles.csv", SEED / "never.csv", out)
    wb = openpyxl.load_workbook(out)
    assert wb.sheetnames == ["Companies", "Roles & keywords", "Never show me", "Jobs found"]
    assert [c.value for c in wb["Jobs found"][1]] == JOBS_HEADERS and wb["Jobs found"].max_row == 1
    cfg = parse_sheet_export(out)
    with open(SEED / "companies.csv", newline="") as f:
        active = [r for r in csv.DictReader(f) if r["active"] == "Y"]
    assert len(cfg.companies) == len(active) >= 80
    assert "Chief of Staff" in cfg.roles and cfg.never == []
    assert cfg.companies[0].careers_url == active[0]["careers_url"]
    assert cfg.companies[0].priority == int(active[0]["priority"]) and cfg.companies[0].active


def test_parse_reads_by_header_and_known_jobs(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Companies"
    ws.append(["Active", "Notes", "Name", "Careers URL", "Track", "Geography", "Priority"])
    ws.append(["Y", "x", "Active Co", "https://jobs.lever.co/a", "operator", "London", 1])
    ws.append(["N", "", "Paused Co", "https://jobs.lever.co/b", "operator", "London", 1])
    ws.append(["", "", "Blank Active Co", "", "operator", "London", 1])
    wb.create_sheet("Roles & keywords").append(["Role"])
    never = wb.create_sheet("Never show me")
    never.append(["Entry"])
    never.append(["Graduate"])
    jobs = wb.create_sheet("Jobs found")
    jobs.append(JOBS_HEADERS)
    jobs.append(["2026-12-20", "Acme", "Associate", "London", "Operator", "Kernel", "6", "r", "p", "s",
                 "https://a/1", "applied"])
    path = tmp_path / "s.xlsx"
    wb.save(path)
    cfg = parse_sheet_export(path)
    assert [c.name for c in cfg.companies] == ["Active Co"]
    assert cfg.never == ["Graduate"]
    assert "https://a/1" in cfg.known_links and "acme|associate|London" in cfg.known_keys


def test_bucket_thresholds():
    assert [jj(s).bucket for s in (10, 7, 6, 5, 4, 0)] == ["strong", "strong", "possible", "possible", "misfit", "misfit"]


def test_to_sheet_rows_order_and_visa_tag():
    rows = to_sheet_rows([jj(5), jj(9, visa="no sponsorship: Graduate visa only")], date(2026, 12, 21))
    assert rows[0][6] == "9" and rows[0][7] == "[no sponsorship: Graduate visa only] fits"
    assert rows[0][0] == "2026-12-21" and rows[0][4] == "Operator" and rows[0][11] == "new"
    assert all(len(r) == 12 for r in rows) and rows[1][7] == "fits"
