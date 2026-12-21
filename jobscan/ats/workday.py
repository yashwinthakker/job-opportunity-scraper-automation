from __future__ import annotations

import time

from jobscan.models import Job

PAGE = 20


def fetch_workday(ref, company: str, http, max_jobs: int = 2000, sleep=None) -> tuple[list[Job], str | None]:
    """Page through a Workday tenant; return (jobs, truncation note or None)."""
    sleep = sleep or time.sleep
    url = f"https://{ref.host}/wday/cxs/{ref.slug}/{ref.site}/jobs"
    jobs: list[Job] = []
    total = None
    offset = 0
    while offset < max_jobs:
        if offset:
            sleep(0.2)
        data = http.post_json(url, {"appliedFacets": {}, "limit": PAGE, "offset": offset, "searchText": ""})
        if total is None:
            total = data.get("total", 0)
        postings = data.get("jobPostings", [])
        for p in postings:
            path = p.get("externalPath", "")
            bullets = p.get("bulletFields") or []
            jid = bullets[0] if bullets else path
            jobs.append(Job(company=company, title=(p.get("title") or "").strip(),
                            location=(p.get("locationsText") or "").strip(),
                            url=f"https://{ref.host}/{ref.site}{path}", source="careers:workday",
                            ats_id=f"workday:{ref.slug}:{jid}", posted=p.get("postedOn")))
        offset += PAGE
        if not postings or offset >= total:
            break
    jobs = jobs[:max_jobs]
    note = f"{company} ({len(jobs)} of {total} jobs)" if total and len(jobs) < total else None
    return jobs, note
