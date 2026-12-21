from __future__ import annotations

import json
from typing import Any

import requests

TIMEOUT = 20
HEADERS = {"User-Agent": "job-scan/1.0", "Accept": "application/json, text/*;q=0.8"}


class HttpError(Exception):
    def __init__(self, url: str, reason: str):
        super().__init__(f"{reason} for {url}")
        self.url = url
        self.reason = reason


class Http:
    def __init__(self, session=None):
        self.session = session or requests.Session()

    def _send(self, method: str, url: str, **kw):
        try:
            resp = getattr(self.session, method)(url, timeout=TIMEOUT, headers=HEADERS, **kw)
        except requests.RequestException as e:
            raise HttpError(url, type(e).__name__) from e
        if not 200 <= resp.status_code < 300:
            raise HttpError(url, f"HTTP {resp.status_code}")
        return resp

    @staticmethod
    def _json(url: str, resp) -> Any:
        if "html" in resp.headers.get("content-type", "").lower():
            raise HttpError(url, "HTML instead of JSON")
        try:
            return resp.json()
        except (ValueError, json.JSONDecodeError) as e:
            raise HttpError(url, "invalid JSON") from e

    def get_json(self, url: str) -> Any:
        return self._json(url, self._send("get", url))

    def post_json(self, url: str, body: dict) -> Any:
        return self._json(url, self._send("post", url, json=body))

    def get_text(self, url: str) -> str:
        return self._send("get", url).text
