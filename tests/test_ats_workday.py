from jobscan.ats import AtsRef, detect_ats, fetch_ats
from jobscan.ats.workday import fetch_workday
from tests.conftest import FakeHttp

HOST = "ubs.wd3.myworkdayjobs.com"
REF = AtsRef("workday", "ubs", host=HOST, site="UBS_Experienced_Professionals")
API = f"https://{HOST}/wday/cxs/ubs/UBS_Experienced_Professionals/jobs"


def body(offset):
    return {"appliedFacets": {}, "limit": 20, "offset": offset, "searchText": ""}


def page(start, count, total):
    # Workday reports the real total only on the first page; later pages often say 0.
    return {"total": total if start == 0 else 0, "jobPostings": [
        {"title": f"Associate {i}", "externalPath": f"/job/London/Associate_R{i}",
         "locationsText": "London", "postedOn": "Posted Today", "bulletFields": [f"R{i}"]}
        for i in range(start + 1, start + count + 1)]}


def http_with_pages():
    return FakeHttp({FakeHttp.post_key(API, body(0)): page(0, 20, 25),
                     FakeHttp.post_key(API, body(20)): page(20, 5, 25)})


def test_detect_workday():
    assert detect_ats("https://ubs.wd3.myworkdayjobs.com/en-US/UBS_Experienced_Professionals") == REF
    assert detect_ats("https://ubs.wd3.myworkdayjobs.com/UBS_Experienced_Professionals/details/x") == REF


def test_workday_paginates_and_maps():
    jobs, note = fetch_workday(REF, "UBS", http_with_pages(), sleep=lambda s: None)
    assert len(jobs) == 25 and note is None
    j = jobs[0]
    assert j.url == "https://ubs.wd3.myworkdayjobs.com/UBS_Experienced_Professionals/job/London/Associate_R1"
    assert (j.ats_id, j.location, j.source, j.posted) == ("workday:ubs:R1", "London", "careers:workday", "Posted Today")


def test_workday_truncates_and_reports():
    jobs, note = fetch_workday(REF, "UBS", http_with_pages(), max_jobs=20, sleep=lambda s: None)
    assert len(jobs) == 20 and note == "UBS (20 of 25 jobs)"


def test_fetch_ats_dispatches_workday(monkeypatch):
    monkeypatch.setattr("jobscan.ats.workday.time.sleep", lambda s: None)
    assert len(fetch_ats(REF, "UBS", http_with_pages())) == 25
