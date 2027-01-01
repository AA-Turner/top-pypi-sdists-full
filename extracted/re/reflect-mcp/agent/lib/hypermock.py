# @scry.entry
# id: code.hypermock~8f43aabe
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:hypermock", "hypermock", "topic:mocks", "mocks", "topic:opus", "opus", "scope:lib", "lib", "topic:cli", "cli"]
# summary: >
#   reflect hypermock: one direct claude-opus-5-6 call (effort low, through
#   the Agent SDK on the box's login) writes a rough single-file HTML mock, saved at agent/design/mocks/hyper/<scry-id>/ in the
#   product's theme. start() makes the job and a "still making it" page;
#   generate() calls the model, writes the mock, and for a full page sends the
#   originator an inbox item with the /scry link. 30 seconds is a target: the
#   call has no total time limit and only an API error stops it. No spend cap
#   on the tool. Jobs: agent/runtime/state/hypermock/<id>.json. Also:
#   hypermock, fast mock, Opus mock, quick mock, widget or page, pick_size,
#   mint_id, recent_jobs, python -m agent.lib.hypermock.
# rationale: >
#   The originator wants a mock in 15 to 30 seconds; a track wake takes
#   minutes (question 944).
# applies: >
#   changing how a hypermock is made, saved, sized or delivered, debugging a
#   mock stuck at "still making it", reading hypermock timings and cost
# seeded_questions:
#   - "How does reflect hypermock work?"
#   - "Where are hypermocks saved?"
#   - "Does hypermock have a timeout or a spend cap?"
#   - "Why is a hypermock stuck on still making it?"
# @scry.entry.end
"""One Opus call -> one rough HTML mock. ``reflect hypermock``."""
from __future__ import annotations

import asyncio
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from agent.lib import hypermock_html as hh
from agent.lib import hypermock_theme as ht

MODEL, MODEL_NAME = "claude-opus-5-6", "Opus 5.6"
EFFORT = "low"  # Opus 5.6 always thinks; low keeps a mock near the target
TARGET_S = 30
MAX_TOKENS = {"widget": 4000, "page": 9000}
# Opus 5.6 list price per token: $4 in, $20 out, $5 cache write (5 min), $0.20
# cache read per million. Read 2026-12-26 on
# platform.claude.com/docs/en/about-claude/pricing.
USD_IN, USD_OUT = 4e-6, 20e-6
USD_CACHE_WRITE, USD_CACHE_READ = 5e-6, 0.2e-6
CALLERS = ("track", "control", "chat", "overseer")
MOCKS_REL = "agent/design/mocks/hyper"
JOBS_REL = "agent/runtime/state/hypermock"
ID_RE = re.compile(r"^(?:design\.hypermock~[0-9a-f]{8}|unmarked-[0-9a-f]{8})$")

SIZE_WORDS = {
    "widget": ("button", "card", "widget", "panel", "toggle", "switch", "chip", "badge", "input",
               "modal", "popup", "pop-up", "dropdown", "menu", "banner", "toast", "tooltip", "bar",
               "row", "picker", "slider", "field", "component", "dialog", "sheet", "tile", "list",
               "stepper", "avatar", "spinner", "tabs"),
    "page": ("page", "screen", "landing", "homepage", "website", "site", "dashboard", "app",
             "flow", "layout"),
}

SYSTEM = """You write a rough, quick UI mock as one self-contained HTML file, to check the shape of an idea. Reply with the HTML only, starting with <!doctype html>: no Markdown fences, no words before or after.
- No external resources: no CDN, no web fonts, no image URLs, no network calls. Inline CSS, and a little inline JavaScript only where a tap should do something.
- Icons are inline SVG in the Lucide style (viewBox 0 0 24 24, fill none, stroke currentColor). Never emoji or unicode symbols as icons.
- Inputs, selects and textareas use font-size 16px.
- It reads well on a 390px phone and on desktop, with no sideways scroll.
- The theme's CSS variables are already defined for the page. Use var(--name) for colors and fonts and set the body background and text color from them. Never define a new palette.
- Be fast: short CSS, no comments, brief realistic sample text."""

SIZE_PROMPT = {
    "widget": ("A widget: only the component itself, centred, with no page header, navigation "
               "or footer. Under 90 lines."),
    "page": "A full page, about one or two screens of sections. Under 220 lines.",
}


@dataclass
class Reply:
    text: str
    tokens_in: int = 0
    tokens_out: int = 0
    stop_reason: str = ""
    cache_write: int = 0  # parts of tokens_in billed at the cache prices
    cache_read: int = 0

    @property
    def cost_usd(self) -> float:
        plain = self.tokens_in - self.cache_write - self.cache_read
        return round(plain * USD_IN + self.cache_write * USD_CACHE_WRITE
                     + self.cache_read * USD_CACHE_READ + self.tokens_out * USD_OUT, 6)


def call_model(system: str, prompt: str, max_tokens: int) -> Reply:
    """One Opus call with no total time limit (30 s is a target only).
    A dead connection still ends: after 10 minutes at the latest."""
    from agent.lib import llm
    from agent.lib.credentials import bootstrap_reflect_credentials
    bootstrap_reflect_credentials()
    scheme = os.environ.get("REFLECT_CREDENTIAL_SCHEME", "")
    # The box's login refuses a raw Opus call, so it goes through the SDK.
    via_proxy_sdk = llm._proxy_needs_sdk(MODEL, scheme)
    if via_proxy_sdk or scheme in ("cli", "aws_bedrock"):
        got = asyncio.run(llm._sdk_call_usage(
            prompt, model=MODEL, max_tokens=max_tokens, timeout_s=600.0, system=system,
            isolated=via_proxy_sdk, effort=EFFORT, cap_output=True))
        return Reply(got.text, got.prompt_tokens, got.output_tokens, got.stop_reason,
                     got.cache_write_tokens, got.cache_read_tokens)
    import anthropic
    # anthropic re-exports the Timeout class of whichever httpx it uses
    # (httpx2 from SDK 2.x), so this works across SDK versions.
    client = anthropic.Anthropic(timeout=anthropic.Timeout(None, connect=15.0, read=600.0))
    with client.messages.stream(model=MODEL, max_tokens=max_tokens, system=system,
                                extra_body={"output_config": {"effort": EFFORT}},
                                messages=[{"role": "user", "content": prompt}]) as stream:
        msg = stream.get_final_message()
    text = "".join(getattr(b, "text", "") for b in msg.content)
    used = msg.usage
    write = getattr(used, "cache_creation_input_tokens", 0) or 0
    read = getattr(used, "cache_read_input_tokens", 0) or 0
    return Reply(text, used.input_tokens + write + read, used.output_tokens,
                 msg.stop_reason or "", write, read)


_MINT = ("import sqlite3,sys\nfrom scry.service.mint import mint\n"
         "c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True,timeout=5)\n"
         "print(mint(c,'entry','design.hypermock')['id'])")


def mint_id(root: Path) -> Optional[str]:
    """An id from scry's own mint, or None when scry cannot be run."""
    try:
        from agent.lib.scry_path import resolve_project_db
        exe = shutil.which("scry") or str(Path.home() / ".local/bin/scry")
        python = Path(exe).read_text(errors="replace").splitlines()[0].removeprefix("#!").strip()
        out = subprocess.run([python, "-I", "-c", _MINT, str(resolve_project_db(Path(root)))],
                             capture_output=True, text=True, timeout=20, check=True)
        got = out.stdout.strip()
        return got if ID_RE.match(got) else None
    except Exception:  # noqa: BLE001 — the mock is still made, unmarked
        return None


def pick_size(request: str, size: Optional[str] = None) -> str:
    """widget or page: the flag, else the first word of either kind."""
    if size in MAX_TOKENS:
        return size
    low = (request or "").lower()
    if re.search(r"\b(full|whole|entire)[ -](page|screen)\b|\blanding page\b", low):
        return "page"
    first = {}
    for kind, words in SIZE_WORDS.items():
        m = re.search(r"\b(?:%s)(?:s|es)?\b" % "|".join(map(re.escape, words)), low)
        if m:
            first[kind] = m.start()
    return min(first, key=first.get) if first else "widget"


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def mock_path(root: Path, job_id: str) -> Path:
    return Path(root) / MOCKS_REL / job_id / "index.html"


def _job_path(root: Path, job_id: str) -> Path:
    return Path(root) / JOBS_REL / f"{job_id}.json"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Threads of one process write the same files (open-page.txt on every
    # page change), so each write has its own temp file.
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".",
                               suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            os.fchmod(f.fileno(), 0o644)
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _save(root: Path, job: dict) -> None:
    _write(_job_path(root, job["id"]), json.dumps(job, indent=1))


def get_job(root: Path, job_id: str) -> Optional[dict]:
    if not ID_RE.match(job_id or ""):
        return None
    try:
        return json.loads(_job_path(root, job_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_html(root: Path, job_id: str) -> str:
    if not ID_RE.match(job_id or ""):
        return ""
    try:
        return mock_path(root, job_id).read_text(encoding="utf-8")
    except OSError:
        return ""


def recent_jobs(root: Path, *, since_s: float = 86400, limit: int = 20) -> list[dict]:
    """The mocks asked for by the originator's side (not by tracks), oldest first."""
    floor = time.time() - since_s
    jobs = []
    folder = Path(root) / JOBS_REL
    for path in folder.glob("*.json") if folder.is_dir() else ():
        try:
            if path.stat().st_mtime < floor:
                continue
            job = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if job.get("caller") != "track" and job.get("created_ts", 0) >= floor:
            jobs.append(job)
    return sorted(jobs, key=lambda j: j.get("created_ts", 0))[-limit:]


def note_open_page(root: Path, path: str) -> None:
    """The dashboard page the originator has open, as their browser last said."""
    path = (path or "").strip()[:500]
    if path.startswith("/"):
        _write(Path(root) / JOBS_REL / "open-page.txt", path)


def open_page(root: Path, max_age_s: float = 3600) -> Optional[str]:
    path = Path(root) / JOBS_REL / "open-page.txt"
    try:
        if time.time() - path.stat().st_mtime > max_age_s:
            return None
        return path.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def _track_env() -> str:
    name = os.environ.get("REFLECT_TRACK", "").strip()
    return "" if name == "main" else name


def start(root: Path, request: str, *, size: Optional[str] = None, product: Optional[str] = None,
          caller: Optional[str] = None, track: Optional[str] = None, page: Optional[str] = None) -> dict:
    """Make the job and its "still making it" page. No model call."""
    root = Path(root)
    request = " ".join((request or "").split())
    if not request:
        raise ValueError("say what to mock")
    from agent.lib.secret_redact import redact
    request = redact(request)[0][:4000]
    if caller not in CALLERS:
        caller = "track" if (track or _track_env()) else "control"
    if caller == "track":
        track = track or _track_env() or None
    theme = ht.pick_theme(root, request, product=product, track=track,
                          page=page or open_page(root))
    minted = mint_id(root)
    job_id = minted or f"unmarked-{secrets.token_hex(4)}"
    job = {"id": job_id, "marked": bool(minted), "request": request,
           "model": MODEL, "model_name": MODEL_NAME,
           "size": pick_size(request, size), "caller": caller, "track": track,
           "theme": theme.label, "theme_product": theme.product, "theme_how": theme.how,
           "theme_source": theme.source, "css": theme.css, "status": "making",
           "created": _now(), "created_ts": time.time(),
           "path": f"{MOCKS_REL}/{job_id}/index.html",
           "scry_path": f"/scry/{job_id}" if minted else f"/fs/{MOCKS_REL}/{job_id}/index.html",
           "preview_path": f"/preview/reflection/hyper/{job_id}/"}
    _write(mock_path(root, job_id), hh.notice_page(job, theme.css, "Still making this mock.", refresh=True))
    _save(root, job)
    return job


def _tell_originator(root: Path, job: dict) -> None:
    """A full page's inbox item: the mock, or why there is none."""
    from agent.cli.ops.track import send_to_track
    from agent.lib.dashboard_url import dashboard_url
    title = hh.plain(job["request"], 70).replace("[", "(").replace("]", ")")
    link = dashboard_url() + job["scry_path"]
    if job["status"] == "done":
        subject = f"Hypermock ready: {title}"[:110]
        body = (f"Your page mock is ready: [{title}]({link}). Open it and tap View Live Preview.\n\n"
                f"{job['theme']}. Made in {job['seconds']:.0f} s.")
        summary = f"A rough page mock of '{title}' is ready. Open it and tap View Live Preview."
    else:
        subject = f"Hypermock failed: {title}"[:110]
        body = f"The page mock [{title}]({link}) was not made. The model call failed: {job['error']}"
        summary = f"The page mock of '{title}' was not made: the model call failed."
    try:
        res = send_to_track("originator", body, tracks_dir=Path(root) / "agent/runtime/tracks",
                            sender=job.get("track") or "reflect-worker", kind="report",
                            subject=subject, summary=summary[:480], question=False)
        job["inbox"] = res.get("dashboard_link") if res.get("ok") else None
        if not res.get("ok"):
            job["inbox_error"] = str(res.get("message"))[:300]
    except Exception as exc:  # noqa: BLE001 — the mock stands without the notice
        job["inbox_error"] = f"{type(exc).__name__}: {exc}"[:300]


def generate(root: Path, job_id: str) -> dict:
    """Call the model for a started job and save the mock."""
    root = Path(root)
    job = get_job(root, job_id)
    if job is None:
        raise ValueError(f"no hypermock job {job_id}")
    if job["status"] != "making":
        return job
    size = job["size"]
    prompt = (f"{SIZE_PROMPT[size]}\n\nTheme, already defined on the page:\n{job['css']}\n\n"
              f"Mock this request:\n<request>\n{job['request']}\n</request>")
    job.update(model=MODEL, model_name=MODEL_NAME)
    t0 = time.monotonic()
    try:
        reply = call_model(SYSTEM, prompt, MAX_TOKENS[size])
        if not reply.text.strip():
            raise RuntimeError("the model sent an empty reply")
        page = hh.mock_page(job, job["css"], reply.text)
        job.update(status="done", tokens_in=reply.tokens_in, tokens_out=reply.tokens_out,
                   cost_usd=reply.cost_usd)
        if reply.stop_reason == "max_tokens":
            job["note"] = "The reply hit its length limit, so the end of the mock is cut off."
    except Exception as exc:  # noqa: BLE001 — reported to the caller
        job.update(status="error", error=f"{type(exc).__name__}: {exc}"[:500])
        page = hh.notice_page(job, job["css"], f"The mock was not made. {job['error']}")
    job["seconds"] = round(time.monotonic() - t0, 1)
    job["over_target"] = job["seconds"] > TARGET_S
    _write(mock_path(root, job_id), page)
    if size == "page":
        _tell_originator(root, job)
    _save(root, job)
    return job


def run(root: Path, request: str, **kwargs) -> dict:
    return generate(root, start(root, request, **kwargs)["id"])


def spawn(root: Path, job_id: str) -> None:
    """generate() in a process of its own, so the caller can answer at once."""
    log = Path(root) / JOBS_REL / f"{job_id}.log"
    with log.open("ab") as fh:
        subprocess.Popen([sys.executable, "-m", "agent.lib.hypermock", str(root), job_id],
                         stdin=subprocess.DEVNULL, stdout=fh, stderr=fh, cwd=str(root),
                         env={**os.environ, "REFLECT_PROJECT": str(root)}, start_new_session=True)


if __name__ == "__main__":
    generate(Path(sys.argv[1]), sys.argv[2])
