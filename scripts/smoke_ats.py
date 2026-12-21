"""Live check: fetch one public board per ATS kind and print job counts (run from the repo root)."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from jobscan.ats import detect_ats, fetch_ats  # noqa: E402
from jobscan.ats.workday import fetch_workday  # noqa: E402
from jobscan.http import Http  # noqa: E402

if __name__ == "__main__":
    http = Http()
    ok = True
    with open(Path(__file__).parent / "smoke_boards.csv", newline="") as f:
        for row in csv.DictReader(f):
            ref = detect_ats(row["url"])
            try:
                if ref.kind == "workday":
                    jobs, _ = fetch_workday(ref, row["company"], http, max_jobs=40)
                else:
                    jobs = fetch_ats(ref, row["company"], http)
                sample = jobs[0] if jobs else None
                print(f"{row['kind']}: {len(jobs)} jobs" + (f" — e.g. {sample.title} | {sample.location} | {sample.url}" if sample else ""))
                ok &= bool(jobs) and all(j.title and j.url for j in jobs)
            except Exception as e:
                print(f"{row['kind']}: ERROR {e}")
                ok = False
    sys.exit(0 if ok else 1)
