"""Destroy every demo box: droplet, DNS name and the link key.

Also sweeps droplets named ``demo-*`` and DNS names ``demo-<6 hex>.<zone>``
that the registry does not know, so a box made by a run that crashed is
not left running.
"""
from __future__ import annotations

import re
import time
from typing import Any

from . import config, infra
from .store import Store

_DNS_RE = re.compile(rf"^{re.escape(config.HOST_PREFIX)}[0-9a-f]{{6}}\.{re.escape(config.ZONE_NAME)}$")


def _wait_gone(droplet_id: int, status_fn: Any, timeout_s: float = 150) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if status_fn(droplet_id) is None:
            return True
        time.sleep(5)
    return False


def teardown(store: Store, session: str = config.SESSION_SLUG, *, fns: "dict[str, Any] | None" = None,
             wait: bool = True) -> "list[dict[str, str]]":
    f = {"status": infra.droplet_status, "delete": infra.delete_droplet,
         "list": infra.list_droplets, "del_dns": infra.delete_dns,
         "del_route": infra.delete_route, **(fns or {})}
    done: "list[dict[str, str]]" = []
    known: "set[int]" = set()
    for r in store.rows(session, live_only=True):
        what = r.get("host") or r["email"]
        try:
            if r.get("droplet_id"):
                known.add(int(r["droplet_id"]))
                f["delete"](int(r["droplet_id"]))
                if wait and not _wait_gone(int(r["droplet_id"]), f["status"]):
                    raise RuntimeError("droplet still listed after 150 s")
            if r.get("host"):
                f["del_route"](r["host"])
                f["del_dns"](r["host"])
            store.update(session, r["email"], status="destroyed", destroyed_at=time.time(),
                         link_key="", detail="")
            done.append({"what": what, "result": "destroyed"})
        except Exception as exc:  # noqa: BLE001
            done.append({"what": what, "result": f"FAILED: {type(exc).__name__}: {exc}"[:200]})
    for d in f["list"]():
        if int(d["id"]) not in known:
            try:
                f["delete"](int(d["id"]))
                done.append({"what": d["name"], "result": "destroyed (not in the registry)"})
            except Exception as exc:  # noqa: BLE001
                done.append({"what": d["name"], "result": f"FAILED: {type(exc).__name__}: {exc}"[:200]})
    if "sweep_dns" in f:
        names = f["sweep_dns"]()
    else:
        names = [x["name"] for x in infra._cf(
            "GET", f"/zones/{infra.zone_id()}/dns_records?type=A&per_page=200&name.startswith={config.HOST_PREFIX}")]
    for n in names:
        if _DNS_RE.match(n):
            f["del_dns"](n)
            done.append({"what": n, "result": "DNS name removed (not in the registry)"})
    routes = f["sweep_routes"]() if "sweep_routes" in f else infra.route_hosts()
    for n in routes:
        if _DNS_RE.match(n):
            f["del_route"](n)
            done.append({"what": n, "result": "Worker route removed (not in the registry)"})
    return done
