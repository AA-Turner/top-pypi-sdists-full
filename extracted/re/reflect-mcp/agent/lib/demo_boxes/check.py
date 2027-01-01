"""Check that every demo box is up and that a sign-in link would work.

A box passes when its droplet is active, its dashboard answers
``/healthz`` through Cloudflare, ``/login`` shows the email form (when this
machine can mint a box mail token), and a fresh five-minute link token for
its attendee opens the sign-in page with the button. Then a chat probe
signs in with a token of its own, types one line to Reflect (the control
session the Overseer chat uses) and needs a reply. It ends by sending
``/clear`` so the attendee opens a clear chat. A box whose chat already
holds lines is in use: the probe types nothing and clears nothing there.
The probe costs one short turn on the box's Claude key. Last, the Overseer's voice must be set up:
the ElevenLabs key file is on the box and ElevenLabs accepts it for a
read-only list of voice agents. That call runs on the box over SSH, so
the key never leaves it, and no conversation or speech is started.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from agent.lib import demo_link
from agent.runtime.benchmark import bmk6_provisioner as _ssh

from . import boxsetup, config, infra, mail_token
from .store import Store

SshFn = Callable[[str, str, int], str]

# Runs on the box. Prints "missing" when there is no key file, else the HTTP
# status of a read-only list of voice agents. A key that may only read passes
# that list but cannot make the box's voice agent, so a second request writes a
# tool whose config is a number: ElevenLabs refuses it for the missing
# permission, or else for its shape, and creates nothing either way. The key
# goes to curl on its standard input, not on its command line, and only the
# status code and the reason's name come back.
VOICE_CMD = (
    f"f={config.BOX_ROOT}/agent/secrets/{config.ELEVENLABS_SECRET}; "
    '[ -s "$f" ] || { echo missing; exit 0; }; '
    "el() { printf 'header = \"xi-api-key: %s\"\\n' \"$(cat \"$f\")\" | "
    'curl -s -m 20 -K - "$@"; }; '
    "out=$(el -w ' %{http_code}' 'https://api.elevenlabs.io/v1/convai/agents?page_size=1'); "
    'echo "${out##* }"; case "$out" in *ip_not_allowed*) echo ip_not_allowed;; esac; '
    "w=$(el -H 'Content-Type: application/json' -d '{\"tool_config\": 1}' "
    "'https://api.elevenlabs.io/v1/convai/tools'); "
    'case "$w" in *missing_permissions*) echo missing_permissions;; esac'
)


def voice_ok(ip: str, ssh: SshFn) -> "tuple[bool, str]":
    out = ssh(ip, VOICE_CMD, 40).split()
    code = out[0] if out else ""
    if code == "missing":
        return False, "voice: no ElevenLabs key on the box"
    if "ip_not_allowed" in out:
        return False, ("voice: ElevenLabs refuses the box's IP address "
                       "(the key has an IP allowlist)")
    if code != "200":
        return False, f"voice: ElevenLabs answered {code or 'nothing'} to the box's key"
    if "missing_permissions" in out:
        return False, ("voice: the box's key may not create voice agents "
                       "(it needs ElevenLabs' convai_write permission)")
    return True, "voice key accepted"


def _http_get(url: str) -> "tuple[int, str]":
    import requests
    r = requests.get(url, timeout=15, allow_redirects=False,
                     headers={"User-Agent": "reflect-demo-check/1.0"})
    return r.status_code, r.text


PROBE_LINE = "Reply with the single word: ok"


def chat_probe(row: "dict[str, Any]", *, http: Any = None, poll_s: float = 2.0,
               timeout_s: float = 120.0) -> "tuple[bool, str]":
    """Type one line to Reflect on the box and wait for a reply.

    A chat that already holds lines is somebody's: nothing is typed or cleared.
    Otherwise signs in with a fresh five-minute token (not the one emailed to the attendee), posts
    to /voice/reflect/send and reads /voice/reflect/chat until the turn is done or failed.
    ``http`` is a requests-style session (tests pass a fake)."""
    if http is None:
        import requests
        http = requests.Session()
        http.headers["User-Agent"] = "reflect-demo-check/1.0"
    base = f"https://{row['host']}"
    token = demo_link.mint(row["link_key"], row["email"], ttl_s=300)
    r = http.post(f"{base}/login/link", data={"t": token}, allow_redirects=False, timeout=20)
    if r.status_code != 303:
        return False, f"chat: sign-in {r.status_code}"
    r = http.get(f"{base}/voice/reflect/chat", timeout=20)
    if r.status_code != 200:
        return False, f"chat: read {r.status_code}"
    if any(t.get("text") != "/clear" for t in (r.json().get("turns") or [])):
        return True, "chat: in use, left as it is"
    r = http.post(f"{base}/voice/reflect/send", json={"text": PROBE_LINE}, timeout=20)
    if r.status_code != 200:
        return False, f"chat: send {r.status_code}"
    turn_id = (r.json().get("turn") or {}).get("id")
    deadline = time.monotonic() + timeout_s
    verdict: "tuple[bool, str]" = (False, f"chat: no reply in {timeout_s:.0f}s")
    while True:
        r = http.get(f"{base}/voice/reflect/chat", timeout=20)
        turn = next((t for t in (r.json().get("turns") or []) if t.get("id") == turn_id), None)
        if turn and turn.get("status") == "error":
            verdict = (False, f"chat: {turn.get('error') or 'turn failed'}"[:200])
            break
        if turn and turn.get("status") == "done":
            ok = bool((turn.get("reply") or "").strip())
            verdict = (ok, "chat: Reflect replied" if ok else "chat: empty reply")
            break
        if time.monotonic() >= deadline:
            break
        time.sleep(poll_s)
    try:
        http.post(f"{base}/voice/reflect/send", json={"text": "/clear"}, timeout=20)
    except Exception:  # noqa: BLE001 - the verdict stands
        pass
    return verdict


def check_one(row: "dict[str, Any]", *, http_get: "Callable[[str], tuple[int, str]] | None" = None,
              status_fn: "Callable[[int], str | None] | None" = None,
              chat_fn: "Callable[[dict[str, Any]], tuple[bool, str]] | None" = None,
              ssh_fn: "SshFn | None" = None) -> "tuple[bool, str]":
    get = http_get or _http_get
    ssh = ssh_fn or _ssh._ssh_run
    status = status_fn or infra.droplet_status
    if row.get("status") != "ready" or not row.get("host"):
        return False, f"box is {row.get('status')}"
    try:
        st = status(int(row["droplet_id"]))
        if st != "active":
            return False, f"droplet {st or 'gone'}"
        code, body = get(f"https://{row['host']}/healthz")
        if code != 200 or '"ok"' not in body:
            return False, f"healthz {code}"
        if mail_token.signing_key():
            code, body = get(f"https://{row['host']}/login")
            if code != 200 or 'name="email"' not in body:
                return False, "login page has no email form; run bin/demo-boxes mail"
        token = demo_link.mint(row["link_key"], row["email"], ttl_s=300)
        code, body = get(demo_link.link_url(row["host"], token))
        if code != 200 or 'data-demo-link="ok"' not in body:
            return False, f"sign-in page {code}"
        ok, detail = (chat_fn or chat_probe)(row)
        if not ok:
            return False, detail
        voice, vdetail = voice_ok(row["ip"], ssh)
        if not voice:
            return False, vdetail
        chat = "Reflect replies in the chat" if detail == "chat: Reflect replied" else detail
        return True, f"up, sign-in page opens, {chat}, {vdetail}"
    except Exception as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc}"[:200]


def check_all(store: Store, session: str = config.SESSION_SLUG, *, workers: int = 10,
              only: "set[str] | None" = None, **kw: Any) -> "list[dict[str, Any]]":
    rows = [r for r in store.rows(session, live_only=True)
            if not only or r["email"] in {e.lower() for e in only}]
    if rows and not kw.get("ssh_fn"):
        boxsetup.use_ssh_key()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        res = list(ex.map(lambda r: check_one(r, **kw), rows))
    out = []
    for r, (ok, detail) in zip(rows, res):
        store.update(session, r["email"], check_at=time.time(), check_ok=1 if ok else 0,
                     check_detail=detail)
        out.append({"email": r["email"], "host": r.get("host") or "", "ok": ok, "detail": detail})
    return out
