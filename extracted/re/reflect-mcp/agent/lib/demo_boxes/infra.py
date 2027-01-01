"""DigitalOcean droplets and Cloudflare DNS for demo boxes.

The droplet calls reuse the benchmark provisioner's helpers
(agent/runtime/benchmark/bmk6_provisioner.py); only the listing by name
prefix and the DNS calls are new.
"""
from __future__ import annotations

from typing import Any

from agent.runtime.benchmark import bmk6_provisioner as _do

from . import config

CF_API = "https://api.cloudflare.com/client/v4"


def do_token() -> str:
    return config.read_secret("do-api-token")


def image_id() -> str:
    return config.read_secret("benchmark-image-id")


def create_droplet(box_id: str) -> int:
    """Create ``demo-<box id>`` from the benchmark snapshot."""
    return _do._do_create_droplet(do_token(), box_id, image_id(),
                                  name=f"{config.DROPLET_PREFIX}{box_id}",
                                  size=config.DROPLET_SIZE)


def wait_active(droplet_id: int, timeout_s: float = 240) -> str:
    return _do.poll_until_active(lambda i: _do._do_get_droplet(do_token(), i),
                                 droplet_id, timeout_s=timeout_s, interval_s=5)


def droplet_status(droplet_id: int) -> "str | None":
    """'active', 'new', ... or None when the droplet does not exist."""
    import requests
    r = requests.get(f"{_do.DO_API_BASE}/droplets/{droplet_id}",
                     headers=_do._do_headers(do_token()), timeout=30)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.json()["droplet"]["status"]


def list_droplets() -> "list[dict[str, Any]]":
    """Every droplet whose name starts with the demo prefix: id, name, ip."""
    import requests
    out, url = [], f"{_do.DO_API_BASE}/droplets?per_page=200"
    while url:
        r = requests.get(url, headers=_do._do_headers(do_token()), timeout=30)
        r.raise_for_status()
        data = r.json()
        for d in data.get("droplets", []):
            if d.get("name", "").startswith(config.DROPLET_PREFIX):
                ip = next((n["ip_address"] for n in d["networks"]["v4"]
                           if n.get("type") == "public"), "")
                out.append({"id": d["id"], "name": d["name"], "ip": ip})
        url = (data.get("links", {}).get("pages", {}) or {}).get("next")
    return out


def delete_droplet(droplet_id: int) -> None:
    _do._do_delete_droplet(do_token(), droplet_id)


# ── Cloudflare DNS ──────────────────────────────────────────────────────────

def _cf(method: str, path: str, **kw: Any) -> Any:
    import requests
    r = requests.request(method, f"{CF_API}{path}", timeout=30, headers={
        "Authorization": f"Bearer {config.read_secret('cloudflare.api_token')}"}, **kw)
    r.raise_for_status()
    data = r.json()
    if not data.get("success"):
        raise RuntimeError(f"Cloudflare {method} {path}: {data.get('errors')}")
    return data["result"]


def zone_id() -> str:
    return _cf("GET", f"/zones?name={config.ZONE_NAME}")[0]["id"]


def host_for(box_id: str) -> str:
    return f"{config.HOST_PREFIX}{box_id}.{config.ZONE_NAME}"


def find_dns(host: str) -> "list[dict[str, Any]]":
    return _cf("GET", f"/zones/{zone_id()}/dns_records?type=A&name={host}")


def ensure_dns(host: str, ip: str) -> str:
    """An A record for ``host`` to ``ip``, proxied. Idempotent; returns its id."""
    body = {"type": "A", "name": host, "content": ip, "proxied": True, "ttl": 1}
    have = find_dns(host)
    if have:
        rec = have[0]
        if rec["content"] != ip or not rec["proxied"]:
            _cf("PUT", f"/zones/{zone_id()}/dns_records/{rec['id']}", json=body)
        return rec["id"]
    return _cf("POST", f"/zones/{zone_id()}/dns_records", json=body)["id"]


def delete_dns(host: str) -> int:
    """Delete every A record for ``host``. Returns how many were removed."""
    recs = find_dns(host)
    for r in recs:
        _cf("DELETE", f"/zones/{zone_id()}/dns_records/{r['id']}")
    return len(recs)


# ── Worker routes ───────────────────────────────────────────────────────────
# The zone has a route "*.reflecttech.ai/*" to the dashboard Worker, which
# would answer for every demo name. A route for the box's own name with no
# script is more specific, so Cloudflare sends that name to the droplet.

def find_route(host: str) -> "list[dict[str, Any]]":
    return [r for r in _cf("GET", f"/zones/{zone_id()}/workers/routes")
            if r["pattern"] == f"{host}/*"]


def ensure_route(host: str) -> str:
    """A route for ``host`` with no Worker on it. Idempotent; returns its id."""
    have = find_route(host)
    if have:
        return have[0]["id"]
    return _cf("POST", f"/zones/{zone_id()}/workers/routes", json={"pattern": f"{host}/*"})["id"]


def delete_route(host: str) -> int:
    recs = find_route(host)
    for r in recs:
        _cf("DELETE", f"/zones/{zone_id()}/workers/routes/{r['id']}")
    return len(recs)


def route_hosts() -> "list[str]":
    """Hosts of every route in the zone, for the teardown sweep."""
    return [r["pattern"][:-2] for r in _cf("GET", f"/zones/{zone_id()}/workers/routes")
            if r["pattern"].endswith("/*")]


def wait_public(host: str, timeout_s: float = 180) -> None:
    """Wait until ``https://<host>/healthz`` answers from the box, not from a
    Worker: a new route takes up to a minute to reach every Cloudflare edge."""
    import time
    import requests
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            r = requests.get(f"https://{host}/healthz", timeout=10,
                             headers={"User-Agent": "reflect-demo-check/1.0"})
            if r.status_code == 200 and '"ok"' in r.text and "<html" not in r.text.lower():
                return
        except requests.RequestException:
            pass
        if time.monotonic() >= deadline:
            raise TimeoutError(f"https://{host}/healthz does not reach the box after {timeout_s:.0f}s")
        time.sleep(5)
