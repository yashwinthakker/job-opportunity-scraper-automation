import re

from jobscan.models import Job

_COMPANY_SUFFIXES = {"ltd", "limited", "inc", "llp", "plc", "llc", "gmbh", "pvt", "private", "co"}


def _words(s: str) -> list[str]:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).split()


def normalise_company(s: str) -> str:
    words = _words(s)
    while words and words[-1] in _COMPANY_SUFFIXES:
        words.pop()
    return " ".join(words)


def normalise_title(s: str) -> str:
    return " ".join(_words(s))


def _text_key(job: Job, region: str) -> str:
    return f"{normalise_company(job.company)}|{normalise_title(job.title)}|{region}"


def dedupe_keys(job: Job, region: str) -> set[str]:
    keys = {_text_key(job, region)}
    if job.ats_id:
        keys.add(job.ats_id)
    return keys


def primary_key(job: Job, region: str) -> str:
    return job.ats_id or _text_key(job, region)
