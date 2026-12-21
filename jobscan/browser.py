from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

CHROMIUM = "/opt/pw-browsers/chromium"
STEP_TIMEOUT = 60
EXTRACT_JS = (
    "JSON.stringify({text: document.body.innerText.slice(0, 40000), "
    "links: [...document.querySelectorAll('a[href]')]"
    ".map(a => [a.innerText.trim().slice(0, 120), a.href]).filter(l => l[0]).slice(0, 600)})"
)


_WALL = re.compile(r"performing security verification|quick security check|access denied|"
                   r"failed to verify your browser|requested url was rejected|http error 429|"
                   r"verify you are human|attention required", re.I)
WALL_MAX_CHARS = 1500  # a real careers page is longer than a security check page


def _is_wall(text: str) -> bool:
    return len(text) < WALL_MAX_CHARS and bool(_WALL.search(text))


class CaptureError(Exception):
    def __init__(self, company: str, reason: str):
        super().__init__(f"{company}: {reason}")
        self.company = company
        self.reason = reason


def _env() -> dict:
    env = dict(os.environ)
    if "AGENT_BROWSER_EXECUTABLE_PATH" not in env and os.path.exists(CHROMIUM):
        env["AGENT_BROWSER_EXECUTABLE_PATH"] = CHROMIUM
    return env


def _decode(stdout: str) -> dict:
    value = json.loads(stdout.strip())
    if isinstance(value, str):  # agent-browser prints the returned string JSON-quoted
        value = json.loads(value)
    if not isinstance(value, dict):
        raise ValueError("not an object")
    return value


def capture_page(company: str, url: str, out_path: Path, run=subprocess.run) -> None:
    """Open url in agent-browser and save its visible text and links for extraction."""
    env = _env()

    def step(*args: str) -> str:
        try:
            done = run(["agent-browser", *args], capture_output=True, text=True,
                       timeout=STEP_TIMEOUT, env=env)
        except subprocess.TimeoutExpired as e:
            raise CaptureError(company, f"{args[0]} timed out") from e
        if done.returncode != 0:
            reason = (done.stderr or done.stdout or "").strip().splitlines()
            raise CaptureError(company, f"{args[0]} failed: {reason[0] if reason else done.returncode}")
        return done.stdout

    try:
        step("open", url)
        step("wait", "3000")
        try:
            data = _decode(step("eval", EXTRACT_JS))
        except (ValueError, json.JSONDecodeError) as e:
            raise CaptureError(company, "unreadable page output") from e
        if _is_wall(data.get("text", "")):
            raise CaptureError(company, "site blocks automated visits (security check)")
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_text(json.dumps(
            {"company": company, "url": url, "text": data.get("text", ""), "links": data.get("links", [])},
            ensure_ascii=False))
    finally:
        try:
            run(["agent-browser", "close"], capture_output=True, text=True, timeout=STEP_TIMEOUT, env=env)
        except subprocess.TimeoutExpired:
            pass
