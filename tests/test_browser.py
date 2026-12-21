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
