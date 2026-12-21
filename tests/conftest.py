import json
from pathlib import Path

import pytest

from jobscan.http import HttpError

FIXTURES = Path(__file__).parent / "fixtures"


def fixture_json(rel: str):
    return json.loads((FIXTURES / rel).read_text())


class FakeHttp:
    """Answers get_json/post_json from a dict keyed by URL (POST: 'POST <url> <sorted json body>')."""

    def __init__(self, responses: dict | None = None):
        self.responses = dict(responses or {})
        self.calls: list[str] = []

    @staticmethod
    def post_key(url: str, body: dict) -> str:
        return f"POST {url} {json.dumps(body, sort_keys=True)}"

    def _answer(self, key: str):
        self.calls.append(key)
        if key not in self.responses:
            raise HttpError(key, "404")
        value = self.responses[key]
        if isinstance(value, Exception):
            raise value
        return value

    def get_json(self, url: str):
        return self._answer(url)

    def post_json(self, url: str, body: dict):
        return self._answer(self.post_key(url, body))

    def get_text(self, url: str) -> str:
        return self._answer(url)


class StubResponse:
    def __init__(self, status=200, headers=None, text=""):
        self.status_code = status
        self.headers = headers or {}
        self.text = text

    def json(self):
        return json.loads(self.text)


class StubSession:
    def __init__(self, status=200, headers=None, text=""):
        self.response = StubResponse(status, headers, text)

    def get(self, url, **kw):
        return self.response

    def post(self, url, **kw):
        return self.response


@pytest.fixture
def fake_http():
    return FakeHttp()
