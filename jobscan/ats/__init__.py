from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

from jobscan.models import Job


@dataclass(frozen=True)
class AtsRef:
    kind: str
    slug: str
    host: str | None = None
    site: str | None = None


_SIMPLE_HOSTS = {
    "boards.greenhouse.io": "greenhouse",
    "job-boards.greenhouse.io": "greenhouse",
    "boards.eu.greenhouse.io": "greenhouse",
    "job-boards.eu.greenhouse.io": "greenhouse",
    "jobs.lever.co": "lever",
    "jobs.eu.lever.co": "lever-eu",
    "jobs.ashbyhq.com": "ashby",
    "careers.smartrecruiters.com": "smartrecruiters",
    "jobs.smartrecruiters.com": "smartrecruiters",
}


def detect_ats(url: str) -> AtsRef | None:
    parsed = urlparse((url or "").strip())
    host = (parsed.hostname or "").lower()
    segments = [s for s in parsed.path.split("/") if s]
    kind = _SIMPLE_HOSTS.get(host)
    if kind:
        if kind == "greenhouse" and segments[:1] == ["embed"]:
            slug = parse_qs(parsed.query).get("for", [""])[0]
            return AtsRef(kind, slug) if slug else None
        return AtsRef(kind, segments[0]) if segments else None
    return None


def fetch_ats(ref: AtsRef, company: str, http) -> list[Job]:
    from jobscan.ats import simple

    fetcher = simple.FETCHERS.get(ref.kind)
    if fetcher is None:
        raise ValueError(f"unknown ATS kind: {ref.kind}")
    return fetcher(ref, company, http)
