from datetime import datetime

import pytest

from jobscan.digest import JudgementError, load_judgements, render_digest, render_failure
from jobscan.models import Job, JudgedJob, NewsItem, RunHealth

RUN_AT = datetime(2026, 12, 21, 8, 0)
HEALTH = RunHealth(companies_checked=2, emails_read=1, feeds_read=1)


def jj(score, title=None, visa="", pay="£95k"):
    job = Job(company="Acme", title=title or f"Role {score}", location="London", url=f"https://a/{score}",
              source="careers:greenhouse")
    return JudgedJob(job=job, region="London", fit_score=score, track="operator", cv="Kernel",
                     reason="CEO-facing ops build-out", pay=pay, visa_tag=visa)


def test_subject_counts_and_sections():
    subject, body = render_digest([jj(9), jj(8), jj(6), jj(2)], [], HEALTH, RUN_AT)
    assert subject == "Job scan — Mon 21 Dec, 08:00 — 2 strong, 1 possible (4 new jobs logged)"
    assert body.index("STRONG FITS") < body.index("POSSIBLE FITS") < body.index("WORTH WATCHING") < body.index("SOURCES:")
    assert "fit 2/10" not in body and "Role 2" not in body


def test_strong_and_possible_entry_formats():
    _, body = render_digest([jj(9, visa="no sponsorship: Graduate visa only"), jj(6)], [], HEALTH, RUN_AT)
    assert ("1. Role 9 — Acme, London — £95k\n"
            "   Operator track · send Kernel CV · fit 9/10 · no sponsorship: Graduate visa only\n"
            "   Why: CEO-facing ops build-out\n"
            "   Apply: https://a/9   (source: careers:greenhouse)") in body
    assert "- Role 6 — Acme, London — £95k — fit 6/10 — https://a/6" in body


def test_strong_fits_ranked_by_score():
    _, body = render_digest([jj(7), jj(10), jj(8)], [], HEALTH, RUN_AT)
    assert body.index("Role 10") < body.index("Role 8") < body.index("Role 7")


def test_no_cap():
    _, body = render_digest([jj(8, title=f"Role {i}") for i in range(60)], [], HEALTH, RUN_AT)
    assert body.count("   Apply: ") == 60


def test_watching_lines():
    items = [NewsItem("Y raises $40M", "https://n/1", "FT Due Diligence", note="Y raised $40M Series B (London, payments)"),
             NewsItem("Z opens Dubai office", "https://n/2", "Wamda")]
    _, body = render_digest([], items, HEALTH, RUN_AT)
    assert "- Y raised $40M Series B (London, payments) — FT Due Diligence — https://n/1" in body
    assert "- Z opens Dubai office — Wamda — https://n/2" in body


def test_sources_line_names_failures_and_truncation():
    h = RunHealth(companies_checked=84, failures=[("Bain", "page changed")], emails_read=12, feeds_read=5,
                  truncated=["UBS (2000 of 3400 jobs)"])
    assert render_digest([], [], h, RUN_AT)[1].rstrip().endswith(
        "SOURCES: 84 companies checked, 1 failed (Bain: page changed); 12 alert emails read; "
        "5 news feeds read; truncated: UBS (2000 of 3400 jobs).")


def test_sources_line_without_failures():
    assert render_digest([], [], HEALTH, RUN_AT)[1].rstrip().endswith(
        "SOURCES: 2 companies checked, 0 failed; 1 alert emails read; 1 news feeds read.")


def test_empty_sections_say_none_today():
    _, body = render_digest([jj(2)], [], HEALTH, RUN_AT)
    assert body.count("(none today)") == 3


def test_failure_message():
    subject, body = render_failure("fetch", "Sheet export unreadable", RUN_AT, HEALTH)
    assert subject == "Job scan FAILED — Mon 21 Dec, 08:00 — fetch"
    assert body.startswith("Sheet export unreadable")
    assert "SOURCES: 2 companies checked" in body
    assert body.rstrip().endswith(
        "Nothing was logged to the Sheet or marked as seen; the next run will pick these jobs up.")
    assert "SOURCES:" not in render_failure("fetch", "boom", RUN_AT)[1]


NEW = [{"key": "a", "keys": ["a"], "region": "London", "company": "Acme", "title": "Associate",
        "location": "London", "url": "https://a", "source": "careers:lever"},
       {"key": "b", "keys": ["b"], "region": "India", "company": "Beta", "title": "CoS",
        "location": "Mumbai", "url": "https://b", "source": "email:linkedin"}]


def good(key, **over):
    j = {"key": key, "fit_score": 7, "track": "operator", "cv": "Kernel", "reason": "fits", "pay": "", "visa_tag": ""}
    j.update(over)
    return j


def test_load_judgements_fills_pay_and_validates():
    judged = load_judgements(NEW, [good("a"), good("b", fit_score=3, reason="", cv="")])
    assert [j.job.company for j in judged] == ["Acme", "Beta"]
    assert judged[0].pay == "pay not listed" and judged[0].region == "London" and judged[1].bucket == "misfit"


def test_load_judgements_rejects_problems():
    with pytest.raises(JudgementError) as e:
        load_judgements(NEW, [good("a", fit_score=11, track="sales"), good("zzz"), good("a", reason="")])
    msg = str(e.value)
    for fragment in ("missing judgement: b", "unknown key: zzz", "fit_score", "track", "empty reason"):
        assert fragment in msg
