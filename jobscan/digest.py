from __future__ import annotations

from datetime import datetime

from jobscan.models import CVS, TRACKS, Job, JudgedJob, NewsItem, RunHealth

PAY_UNKNOWN = "pay not listed"
NONE_TODAY = "(none today)"


class JudgementError(Exception):
    pass


def load_judgements(new_entries: list[dict], judged_raw: list[dict]) -> list[JudgedJob]:
    """Join Claude's judgements to the new jobs, refusing anything missing or malformed."""
    entries = {e["key"]: e for e in new_entries}
    errors: list[str] = []
    by_key: dict[str, dict] = {}
    for raw in judged_raw:
        key = raw.get("key")
        if key not in entries:
            errors.append(f"unknown key: {key}")
            continue
        if key in by_key:
            errors.append(f"duplicate judgement: {key}")
        by_key[key] = raw
        score = raw.get("fit_score")
        if not isinstance(score, int) or isinstance(score, bool) or not 0 <= score <= 10:
            errors.append(f"{key}: fit_score must be an integer 0-10, got {score!r}")
        if raw.get("track") not in TRACKS:
            errors.append(f"{key}: track must be one of {', '.join(TRACKS)}, got {raw.get('track')!r}")
        if raw.get("cv", "") not in CVS:
            errors.append(f"{key}: cv must be Kernel, Davidson Kempner or blank, got {raw.get('cv')!r}")
        if isinstance(score, int) and score >= 5 and not str(raw.get("reason", "")).strip():
            errors.append(f"{key}: empty reason for a fit")
    errors += [f"missing judgement: {k}" for k in entries if k not in by_key]
    if errors:
        raise JudgementError("\n".join(errors))
    judged = []
    for key, entry in entries.items():
        raw = by_key[key]
        judged.append(JudgedJob(job=Job.from_dict(entry), region=entry["region"], fit_score=raw["fit_score"],
                                track=raw["track"], cv=raw.get("cv", ""), reason=str(raw.get("reason", "")).strip(),
                                pay=str(raw.get("pay") or "").strip() or PAY_UNKNOWN,
                                visa_tag=str(raw.get("visa_tag") or "").strip()))
    return judged


def _when(run_at: datetime) -> str:
    return f"{run_at:%a} {run_at.day} {run_at:%b, %H:%M}"


def _sources_line(h: RunHealth) -> str:
    failed = f"{len(h.failures)} failed"
    if h.failures:
        failed += " (" + "; ".join(f"{name}: {reason}" for name, reason in h.failures) + ")"
    parts = [f"{h.companies_checked} companies checked, {failed}", f"{h.emails_read} alert emails read",
             f"{h.feeds_read} news feeds read"]
    if h.truncated:
        parts.append("truncated: " + "; ".join(h.truncated))
    return "SOURCES: " + "; ".join(parts) + "."


def _strong(n: int, j: JudgedJob) -> str:
    tag = f" · {j.visa_tag}" if j.visa_tag else ""
    return (f"{n}. {j.job.title} — {j.job.company}, {j.job.location} — {j.pay}\n"
            f"   {j.track.capitalize()} track · send {j.cv} CV · fit {j.fit_score}/10{tag}\n"
            f"   Why: {j.reason}\n"
            f"   Apply: {j.job.url}   (source: {j.job.source})")


def _possible(j: JudgedJob) -> str:
    tag = f" — {j.visa_tag}" if j.visa_tag else ""
    return f"- {j.job.title} — {j.job.company}, {j.job.location} — {j.pay} — fit {j.fit_score}/10{tag} — {j.job.url}"


def render_digest(judged: list[JudgedJob], watching: list[NewsItem], health: RunHealth,
                  run_at: datetime) -> tuple[str, str]:
    ranked = sorted(judged, key=lambda j: -j.fit_score)
    strong = [j for j in ranked if j.bucket == "strong"]
    possible = [j for j in ranked if j.bucket == "possible"]
    subject = (f"Job scan — {_when(run_at)} — {len(strong)} strong, {len(possible)} possible "
               f"({len(judged)} new jobs logged)")
    sections = [
        "STRONG FITS\n" + ("\n\n".join(_strong(i, j) for i, j in enumerate(strong, 1)) or NONE_TODAY),
        "POSSIBLE FITS\n" + ("\n".join(_possible(j) for j in possible) or NONE_TODAY),
        "WORTH WATCHING\n" + ("\n".join(f"- {n.note or n.title} — {n.source} — {n.url}" for n in watching)
                              or NONE_TODAY),
        _sources_line(health),
    ]
    return subject, "\n\n".join(sections) + "\n"


def render_failure(step: str, error: str, run_at: datetime, health: RunHealth | None = None) -> tuple[str, str]:
    subject = f"Job scan FAILED — {_when(run_at)} — {step}"
    parts = [error.strip()]
    if health is not None:
        parts.append(_sources_line(health))
    parts.append("Nothing was logged to the Sheet or marked as seen; the next run will pick these jobs up.")
    return subject, "\n\n".join(parts) + "\n"
