from __future__ import annotations

from jobscan.keys import dedupe_keys, primary_key
from jobscan.models import Job, SheetConfig
from jobscan.regions import classify_region


def select_new(jobs: list[Job], config: SheetConfig, seen: dict[str, str]) -> tuple[list[dict], dict[str, int]]:
    """Keep jobs in scope that are neither excluded, already seen, nor duplicated within this run."""
    counts = {"input": len(jobs), "out_of_region": 0, "never": 0, "already_seen": 0, "duplicate_in_run": 0, "new": 0}
    never = [n.lower() for n in config.never if n.strip()]
    taken: set[str] = set()
    new: list[dict] = []
    for job in jobs:
        region = classify_region(job.location)
        if region is None:
            counts["out_of_region"] += 1
            continue
        haystack = f"{job.company} {job.title}".lower()
        if any(n in haystack for n in never):
            counts["never"] += 1
            continue
        keys = dedupe_keys(job, region)
        if job.url in config.known_links or keys & config.known_keys or any(k in seen for k in keys):
            counts["already_seen"] += 1
            continue
        if keys & taken:
            counts["duplicate_in_run"] += 1
            continue
        taken |= keys
        new.append({"key": primary_key(job, region), "keys": sorted(keys), "region": region, **job.to_dict()})
    counts["new"] = len(new)
    return new, counts
