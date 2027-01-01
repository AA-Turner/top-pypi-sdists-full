"""Create the demo boxes: one DigitalOcean droplet, DNS name and Reflect
install per sign-up. Safe to run twice: a row that already has a live
droplet keeps it, and a box that is already ready is skipped."""
from __future__ import annotations

import json
import secrets
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from agent.lib import demo_link

from . import boxsetup, config, infra, mail_token
from .store import Store


PYPI_URL = "https://pypi.org/pypi/reflect-mcp/json"


def published_versions() -> "list[str]":
    """Versions of reflect-mcp that PyPI lists with at least one file that
    has not been yanked. Raises on a network or parse error."""
    with urllib.request.urlopen(PYPI_URL, timeout=20) as resp:  # noqa: S310 - fixed https URL
        releases = json.load(resp).get("releases", {})
    return [v for v, files in releases.items()
            if any(not f.get("yanked") for f in files)]


def _key(version: str) -> "tuple[int, ...]":
    return tuple(int(p) for p in version.split(".") if p.isdigit())


def current_version(*, _published_fn: "Callable[[], list[str]] | None" = None) -> str:
    """The version a box installs: the running version when PyPI has it,
    otherwise the newest version PyPI has, with a warning on stderr.

    Units are landed but not always published (PyPI refused uploads after
    0.10.749), so the running version can be one a box cannot install.
    When PyPI cannot be reached the running version is returned, as before.
    """
    from agent.lib.version import running_version
    running = running_version()
    try:
        published = (_published_fn or published_versions)()
    except Exception as exc:  # noqa: BLE001 - offline: keep the old behaviour
        print(f"warning: could not ask PyPI which versions exist ({type(exc).__name__}); "
              f"installing the running version {running}", file=sys.stderr)
        return running
    if running in published or not published:
        return running
    newest = max(published, key=_key)
    print(f"warning: reflect-mcp {running} is not on PyPI; the boxes get the newest "
          f"published version, {newest}", file=sys.stderr)
    return newest


def _live_droplet(row: "dict[str, Any]", status_fn: Callable[[int], "str | None"]) -> "int | None":
    if row.get("droplet_id") and status_fn(int(row["droplet_id"])) is not None:
        return int(row["droplet_id"])
    return None


def provision_one(store: Store, row: "dict[str, Any]", *, version: str,
                  anthropic_key: str, elevenlabs_key: str = "", mail_key: str = "",
                  fns: "dict[str, Any] | None" = None) -> "tuple[str, str]":
    """Provision one row. Returns ``(outcome, detail)``: ``ready``,
    ``skipped`` (already ready) or ``failed``."""
    f = {"status": infra.droplet_status, "list": infra.list_droplets,
         "create": infra.create_droplet, "wait_active": infra.wait_active,
         "dns": infra.ensure_dns, "route": infra.ensure_route, "wait_ssh": boxsetup.wait_ssh,
         "setup": boxsetup.setup_box, "wait_public": infra.wait_public, **(fns or {})}
    s, email = row["session"], row["email"]
    try:
        box_id = row.get("box_id") or secrets.token_hex(3)
        host = infra.host_for(box_id)
        link_key = row.get("link_key") or demo_link.new_key()
        store.update(s, email, box_id=box_id, host=host, link_key=link_key,
                     status="provisioning", detail="")
        did = _live_droplet(row, f["status"])
        if did is None:
            named = [d for d in f["list"]() if d["name"] == f"{config.DROPLET_PREFIX}{box_id}"]
            did = int(named[0]["id"]) if named else int(f["create"](box_id))
        store.update(s, email, droplet_id=did)
        if row.get("status") == "ready" and f["status"](did) == "active":
            f["dns"](host, row["ip"])  # cheap, and repairs a name or route that went missing
            f["route"](host)
            store.update(s, email, status="ready")
            return "skipped", "already ready"
        ip = f["wait_active"](did)
        store.update(s, email, ip=ip)
        store.update(s, email, dns_id=f["dns"](host, ip))
        f["route"](host)
        f["wait_ssh"](ip)
        token = mail_token.mint(host, [email], key=mail_key) if mail_key else ""
        f["setup"](ip, email=email, host=host, link_key=link_key, version=version,
                   anthropic_key=anthropic_key, elevenlabs_key=elevenlabs_key,
                   mail_token=token)
        f["wait_public"](host)
        store.update(s, email, status="ready", detail="", provisioned_at=time.time())
        return "ready", host
    except Exception as exc:  # noqa: BLE001 - one box failing must not stop the rest
        detail = f"{type(exc).__name__}: {exc}"[:400]
        store.update(s, email, status="failed", detail=detail)
        return "failed", detail


def provision(store: Store, session: str = config.SESSION_SLUG, *,
              only: "set[str] | None" = None, limit: "int | None" = None,
              workers: int = config.DEFAULT_WORKERS, version: "str | None" = None,
              max_boxes: int = 80, fns: "dict[str, Any] | None" = None,
              anthropic_key: "str | None" = None,
              elevenlabs_key: "str | None" = None,
              mail_key: "str | None" = None) -> "list[dict[str, str]]":
    rows = [r for r in store.rows(session, live_only=True)
            if not only or r["email"] in {e.lower() for e in only}]
    if limit is not None:
        rows = rows[:limit]
    if len(rows) > max_boxes:
        raise ValueError(f"{len(rows)} boxes is over the limit of {max_boxes}; "
                         "pass --max-boxes to raise it")
    if not rows:
        return []
    version = version or current_version()
    key = anthropic_key or config.read_secret("benchmark-anthropic-key")
    if elevenlabs_key is None:
        try:
            elevenlabs_key = config.read_secret(config.ELEVENLABS_SOURCE_SECRET)
        except FileNotFoundError:
            elevenlabs_key = ""
            print(f"warning: no secret {config.ELEVENLABS_SOURCE_SECRET}; "
                  "demo boxes get no Overseer voice", file=sys.stderr)
    if mail_key is None:
        mail_key = mail_token.signing_key()
        if not mail_key:
            print(f"warning: no secret {config.BOX_MAIL_SECRET}; demo boxes cannot "
                  "mail login codes, only the emailed link signs in", file=sys.stderr)
    if not fns:
        boxsetup.use_ssh_key()
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        results = list(ex.map(
            lambda r: provision_one(store, r, version=version, anthropic_key=key,
                                      elevenlabs_key=elevenlabs_key, mail_key=mail_key,
                                      fns=fns), rows))
    return [{"email": r["email"], "outcome": o, "detail": d} for r, (o, d) in zip(rows, results)]


def put_mail_tokens(store: Store, session: str = config.SESSION_SLUG, *,
                    only: "set[str] | None" = None,
                    put_fn: "Callable[[str, str], None] | None" = None,
                    mail_key: "str | None" = None) -> "list[dict[str, str]]":
    """Give boxes that are already up email-code sign-in, or a fresh token
    when theirs is near its end. Provisioning skips a ready box, so this is
    the step for one that was made without a token."""
    key = mail_token.signing_key() if mail_key is None else mail_key
    if not key:
        raise ValueError(f"no secret {config.BOX_MAIL_SECRET}")
    want = {e.lower() for e in only} if only else None
    rows = [r for r in store.rows(session, live_only=True)
            if r["status"] == "ready" and (want is None or r["email"] in want)]
    if rows and not put_fn:
        boxsetup.use_ssh_key()
    put = put_fn or boxsetup.put_mail_token
    out = []
    for r in rows:
        try:
            put(r["ip"], mail_token.mint(r["host"], [r["email"]], key=key))
            out.append({"email": r["email"], "outcome": "ready", "detail": r["host"]})
        except Exception as exc:  # noqa: BLE001 - one box failing must not stop the rest
            out.append({"email": r["email"], "outcome": "failed",
                        "detail": f"{type(exc).__name__}: {exc}"[:300]})
    return out
