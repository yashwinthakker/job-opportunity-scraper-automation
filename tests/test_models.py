from jobscan.models import Job


def test_job_roundtrip_and_snippet_cap():
    j = Job(company="A", title="T", location="L", url="u", source="careers:lever", snippet="x" * 500)
    assert len(j.snippet) == 300
    assert Job.from_dict(j.to_dict()) == j
