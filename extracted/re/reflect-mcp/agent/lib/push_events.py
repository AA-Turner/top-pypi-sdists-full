# @scry.entry
# id: code.push-events~d529b60a
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:push-notifications", "push-notifications", "topic:notifications", "notifications", "topic:ios", "ios", "scope:lib", "lib", "rate-limit"]
# summary: >
#   Decides whether and how a push goes out, then sends it. notify_user()
#   checks the user's notify.push switch (off sends nothing), takes the
#   user's tokens from push_devices, applies the rate limit, cleans the
#   text (no secret values, no emoji, short), sends through apns and
#   drops tokens Apple reports dead. The rate limit is 5 pushes per user
#   in any 10 minutes; pushes over it are counted, and flush_suppressed()
#   sends one "N more updates" push once the window has room. The four
#   events (a track waiting on the originator, a report back from a
#   directive, a voice ask finishing, a track update on an ask) call notify_originators(), which
#   addresses every user with the inbox role. A body keeps its line breaks, up to 1,500 characters and under the 4 KB APNs payload limit; the title is one line of 60. Also: push rate limit,
#   five per ten minutes, collapse push burst, push-rate.json,
#   notify_user, notify_originators, suppressed pushes, summary push,
#   email off does not turn push off.
# rationale: >
#   One function owns the rules of a push (switch, tokens, rate limit,
#   cleaning), so every event hook behaves the same and a burst of
#   reports cannot flood the originator's phone.
# applies: >
#   adding a push event, changing the push rate limit, debugging a push
#   that did not arrive, changing the push text rules
# seeded_questions:
#   - "What is the push notification rate limit?"
#   - "Why did a push not arrive?"
#   - "Does turning email off turn push off?"
#   - "How do I add a push event?"
# @scry.entry.end
"""Push events: switch, tokens, rate limit, text cleaning, send."""
from __future__ import annotations

import logging
import re
import threading
import time
from pathlib import Path
from typing import Callable, Optional

from agent.lib import apns, notify_prefs, push_devices

logger = logging.getLogger("reflect.push")

RATE_LIMIT = 5          # pushes per user ...
RATE_WINDOW_S = 600     # ... in any ten minutes
TITLE_MAX = 60
BODY_MAX = 1500
# Apple caps a regular remote-notification payload at 4 KB (4096 bytes;
# developer.apple.com "Generating a remote notification"). Stay under it
# with room for the aps wrapper and the url/kind keys.
PAYLOAD_MAX = 4000

# Emoji and pictographs are not allowed in a push (originator rule: no emoji).
_PICTO = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
_lock = threading.Lock()


def rate_path(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "push-rate.json"


def clean(text: str, limit: int, *, multiline: bool = False) -> str:
    """Plain text: no emoji, no markdown marks, no secret values. One line
    unless ``multiline``, which keeps single newlines and paragraph breaks."""
    try:
        from agent.lib.secret_redact import redact  # noqa: PLC0415
        text = redact(text or "")[0]
    except Exception:  # noqa: BLE001
        text = ""  # cannot check for secret values: send no text
    text = _PICTO.sub("", text)
    text = re.sub(r"[`*_#>]+", "", text)
    if multiline:
        lines = [" ".join(ln.split()) for ln in text.replace("\r", "").split("\n")]
        text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    else:
        text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3].rstrip() + "..."


def _payload_size(payload: dict) -> int:
    """Bytes of the JSON body apns.send_push posts."""
    import json  # noqa: PLC0415
    return len(json.dumps(payload).encode())


def build_fitting_payload(title: str, body: str, url: str, kind: str) -> dict:
    """The APNs payload with the body shortened until it is under PAYLOAD_MAX
    bytes (non-ASCII text grows when JSON-escaped)."""
    title = clean(title, TITLE_MAX)
    body = clean(body, BODY_MAX, multiline=True)
    payload = apns.build_payload(title, body, url, kind=kind)
    while body and _payload_size(payload) > PAYLOAD_MAX:
        over = _payload_size(payload) - PAYLOAD_MAX
        body = clean(body, max(0, len(body) - max(over // 6, 1) - 3),
                     multiline=True) if len(body) > 3 else ""
        payload = apns.build_payload(title, body, url, kind=kind)
    return payload


def _load_rate(root: Path) -> dict:
    import json  # noqa: PLC0415
    try:
        data = json.loads(rate_path(root).read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_rate(root: Path, data: dict) -> None:
    from agent.dashboard.user_settings import write_json_atomic  # noqa: PLC0415
    write_json_atomic(rate_path(root), data)


def _room(entry: dict, now: float) -> int:
    recent = [t for t in entry.get("sent", []) if now - t < RATE_WINDOW_S]
    entry["sent"] = recent
    return RATE_LIMIT - len(recent)


def _deliver(root: Path, email: str, payload: dict, collapse_id: str,
             send: Callable) -> int:
    """Send to each of the user's devices; drop dead tokens. Returns the
    number of devices that accepted it."""
    accepted = 0
    for token in push_devices.tokens(root, email):
        result = send(token, payload, collapse_id=collapse_id)
        if result.ok:
            accepted += 1
        elif result.dead_token:
            push_devices.remove(root, email, token)
            logger.info("push: dropped a dead device token for %s", email)
        else:
            logger.warning("push: send refused status=%s reason=%s",
                           result.status, result.reason)
    return accepted


def _worded(root: Path, email: str, kind: str, title: str, body: str,
            source: str, llm: Optional[Callable]) -> tuple[str, str]:
    """The title and body to send. The title is always the one given. A
    user on weblab push-haiku-summary T1 gets Haiku's summary of the whole
    source as the body; anything else, and any failure of the summary,
    gets the body as given (cut by clean())."""
    try:
        from agent.dashboard import weblab  # noqa: PLC0415
        if weblab.treatment(root, email, "push-haiku-summary") != "T1":
            return title, body
        from agent.lib import push_summary  # noqa: PLC0415
        if kind not in push_summary.KINDS:
            return title, body
        out = push_summary.summarize(root, email, kind, title,
                                     source or body, llm=llm, clean=clean)
    except Exception:  # noqa: BLE001 - a push is never held up by this
        logger.warning("push: summary failed, sending cut-off text",
                       exc_info=True)
        return title, body
    return title, (out or body)


def notify_user(root: Path, email: str, kind: str, title: str, body: str, url: str,
                *, collapse_id: str = "", send: Callable = apns.send_push,
                now: Optional[float] = None, source: str = "",
                llm: Optional[Callable] = None) -> str:
    """Send one push to a user. ``source`` is the whole text the push
    is about; a user on weblab push-haiku-summary T1 gets a Haiku-written
    body from it; the title is never Haiku's (``llm`` replaces the Haiku
    call in tests). Returns "sent", "off" (switch off), "no_device",
    "rate_limited" or "failed". An "alarm" has its own switch and is not
    held or counted by the rate limit (agent/lib/alarms.py dedupes it)."""
    if not notify_prefs.push_on(root, email):
        return "off"
    if kind == "alarm" and not notify_prefs.kind_on(root, email, "push", "alarm"):
        return "off"
    if not push_devices.tokens(root, email):
        return "no_device"
    t = now if now is not None else time.time()
    if kind == "alarm":
        payload = build_fitting_payload(title, body, url, kind)
        return "sent" if _deliver(root, email, payload, collapse_id, send) else "failed"
    with _lock:
        data = _load_rate(root)
        entry = data.setdefault(email.lower(), {})
        if _room(entry, t) <= 0:
            entry["suppressed"] = int(entry.get("suppressed", 0)) + 1
            _save_rate(root, data)
            return "rate_limited"
        entry["sent"].append(t)
        _save_rate(root, data)
    title, body = _worded(root, email, kind, title, body, source, llm)
    payload = build_fitting_payload(title, body, url, kind)
    return "sent" if _deliver(root, email, payload, collapse_id, send) else "failed"


def notify_originators(root: Path, kind: str, title: str, body: str, url: str,
                       *, gate: Optional[Callable[[Path, str], bool]] = None,
                       **kw) -> dict[str, str]:
    """Push to every user with the inbox role. {email: outcome}. A
    ``gate(root, email)`` that returns False skips that user ("off")."""
    from agent.lib.users import inbox_emails  # noqa: PLC0415
    return {e: ("off" if gate is not None and not gate(root, e)
                else notify_user(root, e, kind, title, body, url, **kw))
            for e in sorted(inbox_emails())}


def flush_suppressed(root: Path, *, send: Callable = apns.send_push,
                     now: Optional[float] = None) -> dict[str, str]:
    """Send one "N more updates" push to each user whose pushes were held
    back by the rate limit, once their window has room."""
    t = now if now is not None else time.time()
    out: dict[str, str] = {}
    with _lock:
        data = _load_rate(root)
    for email, entry in sorted(data.items()):
        n = int(entry.get("suppressed", 0))
        if n <= 0 or _room(entry, t) <= 0:
            continue
        with _lock:
            data = _load_rate(root)
            entry = data.setdefault(email, {})
            entry["suppressed"] = 0
            _room(entry, t)
            _save_rate(root, data)
        out[email] = notify_user(
            root, email, "summary", "reflect",
            f"{n} more update{'s' if n != 1 else ''} in your inbox", "/inbox",
            collapse_id="summary", send=send, now=t)
    return out
