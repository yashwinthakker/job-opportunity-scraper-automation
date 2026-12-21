import pytest

from jobscan.ats import AtsRef, detect_ats, fetch_ats
from jobscan.http import Http, HttpError
from tests.conftest import StubSession, fixture_json

GH = "https://boards-api.greenhouse.io/v1/boards/acme/jobs"
LEVER = "https://api.lever.co/v0/postings/acme?mode=json"
LEVER_EU = "https://api.eu.lever.co/v0/postings/acme?mode=json"
ASHBY = "https://api.ashbyhq.com/posting-api/job-board/acme?includeCompensation=true"


def sr_url(offset):
    return f"https://api.smartrecruiters.com/v1/companies/Acme1/postings?limit=100&offset={offset}"


def sr_page(start, count, total):
    return {"totalFound": total, "content": [
        {"id": str(i), "name": f"Role {i}", "releasedDate": "2026-12-01T00:00:00.000Z",
         "location": {"city": "Dubai", "country": "ae", "fullLocation": "Dubai, United Arab Emirates"}}
        for i in range(start, start + count)]}


def test_detect_ats_variants():
    assert detect_ats("https://boards.greenhouse.io/monzo") == AtsRef("greenhouse", "monzo")
    assert detect_ats("https://job-boards.eu.greenhouse.io/acme/jobs/123") == AtsRef("greenhouse", "acme")
    assert detect_ats("https://boards.greenhouse.io/embed/job_board?for=acme") == AtsRef("greenhouse", "acme")
    assert detect_ats("https://jobs.lever.co/acme") == AtsRef("lever", "acme")
    assert detect_ats("https://jobs.eu.lever.co/acme") == AtsRef("lever-eu", "acme")
    assert detect_ats("https://jobs.ashbyhq.com/acme?utm=x") == AtsRef("ashby", "acme")
    assert detect_ats("https://careers.smartrecruiters.com/Acme1") == AtsRef("smartrecruiters", "Acme1")
    assert detect_ats("https://www.mckinsey.com/careers/search-jobs") is None
    assert detect_ats("not a url") is None


def test_greenhouse_maps_fields(fake_http):
    fake_http.responses[GH] = fixture_json("ats/greenhouse.json")
    jobs = fetch_ats(AtsRef("greenhouse", "acme"), "Acme", fake_http)
    j = jobs[0]
    assert len(jobs) == 2
    assert (j.company, j.title, j.source, j.ats_id) == ("Acme", "Chief of Staff", "careers:greenhouse", "greenhouse:acme:4001")
    assert j.location == "London, UK" and j.url == "https://job-boards.greenhouse.io/acme/jobs/4001"
    assert j.posted == "2026-12-18T10:00:00-05:00"


def test_lever_maps_fields_and_eu_host(fake_http):
    fake_http.responses[LEVER] = fixture_json("ats/lever.json")
    fake_http.responses[LEVER_EU] = fixture_json("ats/lever.json")
    j = fetch_ats(AtsRef("lever", "acme"), "Acme", fake_http)[0]
    assert (j.title, j.location, j.url, j.ats_id) == (
        "Strategy & Operations Manager", "London", "https://jobs.lever.co/acme/abc-1", "lever:acme:abc-1")
    assert j.posted == "2025-12-17" and j.source == "careers:lever"
    assert fetch_ats(AtsRef("lever-eu", "acme"), "Acme", fake_http)[0].ats_id == "lever-eu:acme:abc-1"


def test_ashby_skips_unlisted_and_keeps_pay(fake_http):
    fake_http.responses[ASHBY] = fixture_json("ats/ashby.json")
    jobs = fetch_ats(AtsRef("ashby", "acme"), "Acme", fake_http)
    assert [j.title for j in jobs] == ["Founder's Associate", "BizOps Lead"]
    assert jobs[0].pay == "£90K – £110K" and jobs[1].pay is None
    assert jobs[0].url == "https://jobs.ashbyhq.com/acme/a1"


def test_smartrecruiters_paginates(fake_http):
    fake_http.responses[sr_url(0)] = sr_page(0, 100, 150)
    fake_http.responses[sr_url(100)] = sr_page(100, 50, 150)
    jobs = fetch_ats(AtsRef("smartrecruiters", "Acme1"), "Acme", fake_http)
    assert len(jobs) == 150
    assert jobs[0].url == "https://jobs.smartrecruiters.com/Acme1/0"
    assert jobs[0].location == "Dubai, United Arab Emirates"


def test_fetch_ats_unknown_kind(fake_http):
    with pytest.raises(ValueError):
        fetch_ats(AtsRef("taleo", "x"), "X", fake_http)


def test_http_error_on_html_body():
    stub = StubSession(status=200, headers={"content-type": "text/html"}, text="<html>")
    with pytest.raises(HttpError):
        Http(session=stub).get_json("https://x")


def test_http_error_on_status():
    stub = StubSession(status=404, headers={"content-type": "application/json"}, text="{}")
    with pytest.raises(HttpError):
        Http(session=stub).get_json("https://x")
