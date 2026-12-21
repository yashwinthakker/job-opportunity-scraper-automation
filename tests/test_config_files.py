import csv
import glob
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_email_sources_valid():
    with open(ROOT / "config" / "email_sources.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows and {r["kind"] for r in rows} <= {"jobs", "news"}
    assert all(r["name"] and r["gmail_query"] for r in rows)
    assert any(r["name"] == "lbs-12twenty" for r in rows)


def test_runbook_mentions_every_cli_command():
    text = (ROOT / "prompts" / "runbook.md").read_text()
    for cmd in ("jobscan fetch", "jobscan merge", "jobscan digest", "jobscan commit-state", "jobscan fail"):
        assert cmd in text


def test_profile_has_spec_values():
    text = (ROOT / "prompts" / "profile.md").read_text()
    for value in ("₹60 lakh", "£85k", "AED 35k", "no sponsorship: Graduate visa only", "Kernel",
                  "Davidson Kempner", "London", "India", "UAE"):
        assert value in text


FORBIDDEN = ("@" + "london.edu", "78" + "27")  # split so this file does not match itself


def test_no_personal_contact_details_committed():
    for path in glob.glob(str(ROOT / "**" / "*"), recursive=True):
        rel = os.path.relpath(path, ROOT)
        if os.path.isfile(path) and not rel.startswith(("run", "build")) and not path.endswith((".xlsx", ".pyc")) and "__pycache__" not in rel:
            text = open(path, errors="ignore").read()
            assert not any(f in text for f in FORBIDDEN), rel
