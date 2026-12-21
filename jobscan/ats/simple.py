from __future__ import annotations

from datetime import datetime, timezone

from jobscan.models import Job


def _job(ref, company, jid, title, location, url, posted=None, pay=None) -> Job:
    return Job(company=company, title=(title or "").strip(), location=(location or "").strip(),
               url=url or "", source=f"careers:{ref.kind}", ats_id=f"{ref.kind}:{ref.slug}:{jid}",
               posted=posted, pay=pay)


def fetch_greenhouse(ref, company, http) -> list[Job]:
    data = http.get_json(f"https://boards-api.greenhouse.io/v1/boards/{ref.slug}/jobs")
    return [_job(ref, company, j["id"], j.get("title"), (j.get("location") or {}).get("name"),
                 j.get("absolute_url"), j.get("updated_at"))
            for j in data.get("jobs", [])]


def _ms_to_date(ms) -> str | None:
    if not ms:
        return None
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).date().isoformat()


def fetch_lever(ref, company, http) -> list[Job]:
    host = "api.eu.lever.co" if ref.kind == "lever-eu" else "api.lever.co"
    data = http.get_json(f"https://{host}/v0/postings/{ref.slug}?mode=json")
    return [_job(ref, company, j["id"], j.get("text"), (j.get("categories") or {}).get("location"),
                 j.get("hostedUrl"), _ms_to_date(j.get("createdAt")))
            for j in data]


def fetch_ashby(ref, company, http) -> list[Job]:
    data = http.get_json(f"https://api.ashbyhq.com/posting-api/job-board/{ref.slug}?includeCompensation=true")
    jobs = []
    for j in data.get("jobs", []):
        if j.get("isListed") is False:
            continue
        pay = (j.get("compensation") or {}).get("compensationTierSummary") or None
        jobs.append(_job(ref, company, j["id"], j.get("title"), j.get("location"), j.get("jobUrl"),
                         j.get("publishedAt"), pay))
    return jobs


def fetch_smartrecruiters(ref, company, http) -> list[Job]:
    jobs, offset = [], 0
    while True:
        data = http.get_json(
            f"https://api.smartrecruiters.com/v1/companies/{ref.slug}/postings?limit=100&offset={offset}")
        content = data.get("content", [])
        for j in content:
            loc = j.get("location") or {}
            location = loc.get("fullLocation") or ", ".join(x for x in (loc.get("city"), loc.get("country")) if x)
            jobs.append(_job(ref, company, j["id"], j.get("name"), location,
                             f"https://jobs.smartrecruiters.com/{ref.slug}/{j['id']}", j.get("releasedDate")))
        offset += 100
        if not content or offset >= data.get("totalFound", 0):
            return jobs


FETCHERS = {
    "greenhouse": fetch_greenhouse,
    "lever": fetch_lever,
    "lever-eu": fetch_lever,
    "ashby": fetch_ashby,
    "smartrecruiters": fetch_smartrecruiters,
}
