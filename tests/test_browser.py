import json
import subprocess

import pytest

from jobscan.browser import CaptureError, capture_page

PAYLOAD = {"text": "Associate London", "links": [["Associate", "https://x/1"]]}


def runner(fail_on=None, eval_stdout=None):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd[1])
        if cmd[1] == fail_on:
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="✗ Navigation failed")
        out = ""
        if cmd[1] == "eval":
            out = eval_stdout if eval_stdout is not None else json.dumps(json.dumps(PAYLOAD))
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
    return run, calls


def test_capture_writes_text_and_links(tmp_path):
    run, calls = runner()
    capture_page("McKinsey", "https://x", tmp_path / "p.json", run=run)
    data = json.loads((tmp_path / "p.json").read_text())
    assert data == {"company": "McKinsey", "url": "https://x", **PAYLOAD}
    assert calls[0] == "open" and calls[-1] == "close"


def test_capture_accepts_unquoted_json(tmp_path):
    run, _ = runner(eval_stdout=json.dumps(PAYLOAD))
    capture_page("A", "https://x", tmp_path / "p.json", run=run)
    assert json.loads((tmp_path / "p.json").read_text())["links"] == PAYLOAD["links"]


def test_capture_failure_raises_and_closes(tmp_path):
    run, calls = runner(fail_on="open")
    with pytest.raises(CaptureError):
        capture_page("A", "https://x", tmp_path / "p.json", run=run)
    assert calls[-1] == "close" and not (tmp_path / "p.json").exists()


def test_capture_garbage_output_raises(tmp_path):
    run, _ = runner(eval_stdout="not json")
    with pytest.raises(CaptureError):
        capture_page("A", "https://x", tmp_path / "p.json", run=run)


@pytest.mark.parametrize("wall", [
    "web.meetcleo.com\nPerforming security verification\n\nThis website uses a security service",
    "Just a quick security check",
    "Access Denied\nYou don't have permission to access this server.",
    "Failed to verify your browser\n\nCode 21\n\nVercel Security Checkpoint",
    "The requested URL was rejected. Please consult with your administrator.",
    "This page isn’t working\n\nHTTP ERROR 429\nReload",
])
def test_capture_reports_security_walls(tmp_path, wall):
    run, _ = runner(eval_stdout=json.dumps(json.dumps({"text": wall, "links": []})))
    with pytest.raises(CaptureError, match="blocks automated visits"):
        capture_page("A", "https://x", tmp_path / "p.json", run=run)
    assert not (tmp_path / "p.json").exists()


def test_capture_long_page_mentioning_access_is_fine(tmp_path):
    text = "Careers at Acme. Access denied roles? No. " + "Associate, London. " * 200
    run, _ = runner(eval_stdout=json.dumps(json.dumps({"text": text, "links": [["Associate", "https://x/1"]]})))
    capture_page("A", "https://x", tmp_path / "p.json", run=run)
    assert (tmp_path / "p.json").exists()
