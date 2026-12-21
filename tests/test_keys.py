from jobscan.keys import dedupe_keys, primary_key
from jobscan.models import Job


def J(company, title, ats_id=None, location="London"):
    return Job(company=company, title=title, location=location, url="u", source="s", ats_id=ats_id)


def test_dedupe_keys_ignore_punctuation_and_suffixes():
    a = J("Riva Money Ltd", "Chief of Staff - CEO Office")
    b = J("Riva Money", "Chief of Staff, CEO Office")
    assert dedupe_keys(a, "London") & dedupe_keys(b, "London")


def test_different_region_is_different_job():
    a = J("Acme", "Associate")
    assert not (dedupe_keys(a, "London") & dedupe_keys(a, "India"))


def test_primary_key_prefers_ats_id():
    assert primary_key(J("Acme", "Associate", ats_id="greenhouse:acme:1"), "London") == "greenhouse:acme:1"
    assert primary_key(J("Acme Inc.", "Associate"), "London") == "acme|associate|London"
