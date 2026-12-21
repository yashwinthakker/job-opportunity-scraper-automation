from jobscan.merge import select_new
from jobscan.models import Job, SheetConfig


def cfg(never=(), links=(), keys=()):
    return SheetConfig(companies=[], roles=[], never=list(never), known_links=set(links), known_keys=set(keys))


def job(company="Acme", title="Associate", location="London", source="careers:greenhouse", ats_id=None, url=None):
    return Job(company=company, title=title, location=location, url=url or f"https://x/{title}", source=source,
               ats_id=ats_id)


LON = job(ats_id="greenhouse:acme:1")
LON_DUP_FROM_EMAIL = job(source="email:linkedin", url="https://linkedin/1")
NYC = job(title="Engineer", location="New York")
BLR = job(title="BizOps", location="Bengaluru")


def test_merge_empty_state_keeps_all_regional_jobs_once():
    new, counts = select_new([LON, LON_DUP_FROM_EMAIL, NYC, BLR], cfg(), {})
    assert [e["region"] for e in new] == ["London", "India"]
    assert counts == {"input": 4, "out_of_region": 1, "never": 0, "already_seen": 0, "duplicate_in_run": 1, "new": 2}
    assert new[0]["key"] == "greenhouse:acme:1"
    assert new[0]["keys"] == sorted(["greenhouse:acme:1", "acme|associate|London"])
    assert new[0]["title"] == "Associate" and new[0]["source"] == "careers:greenhouse"


def test_merge_cross_source_duplicate():
    gh = job(title="Chief of Staff, CEO Office", ats_id="greenhouse:acme:9")
    li = job(title="Chief of Staff - CEO Office", source="email:linkedin")
    new, counts = select_new([gh, li], cfg(), {})
    assert len(new) == 1 and new[0]["source"] == "careers:greenhouse" and counts["duplicate_in_run"] == 1


def test_merge_keeps_unknown_region():
    new, _ = select_new([job(location="")], cfg(), {})
    assert new[0]["region"] == "Unknown"


def test_merge_never_and_seen_and_sheet():
    grad = job(title="Graduate Analyst")
    seen_job = job(title="Seen Role")
    sheet_job = job(title="Logged Role", url="https://logged")
    keyed_job = job(title="Keyed Role")
    fresh = job(title="Fresh Role")
    new, counts = select_new([grad, seen_job, sheet_job, keyed_job, fresh],
                             cfg(never=["graduate"], links=["https://logged"], keys=["acme|keyed role|London"]),
                             {"acme|seen role|London": "2026-12-20"})
    assert [e["title"] for e in new] == ["Fresh Role"]
    assert counts["never"] == 1 and counts["already_seen"] == 3
