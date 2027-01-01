# @scry.entry
# id: code.tour-render-droplet~3fd43c4c
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:tour", "tour", "topic:droplet", "droplet", "topic:digitalocean", "digitalocean"]
# summary: >
#   The DigitalOcean API calls and the SSH access of the tour's render server:
#   its name, tag, region, size, the 84 dollar monthly cap, its own SSH key.
#   The server is found by its name; it is tagged only when the token may
#   make tags. Also: droplet create, destroy, tag:create, reflect-tour-render, scp.
# rationale: >
#   Finding the one server by its name keeps a second one from being made.
# applies: >
#   changing the render server's size or region, its SSH access or the cap
# seeded_questions:
#   - "What size and region is the tour render server?"
#   - "Where is the render server's SSH key?"
# @scry.entry.end
"""The DigitalOcean calls and the SSH access of the tour's render server."""
from __future__ import annotations

import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import requests

from agent.lib.root import resolve_project_root

API = "https://api.digitalocean.com/v2"
NAME = "reflect-tour-render"
TAG = "reflect-tour-render"
REGION = "nyc1"
IMAGE = "ubuntu-24-04-x64"
SIZE = "s-2vcpu-2gb"
# Question 1463 (2026-12-30): about 24 to 84 US dollars a month.
MONTHLY_CAP_USD = 84
TOKEN_SECRET = "do-api-token"
SSH_SECRET = "tour-render.ssh_key"


class RenderError(RuntimeError):
    """A plain reason the command could not do what was asked."""


def secret(name: str) -> str:
    """A secret's value, for use in a call. Never print it."""
    try:
        return (resolve_project_root() / "agent" / "secrets" / name).read_text().strip()
    except OSError:
        raise RenderError(f"the secret {name} is missing") from None


def api(method: str, path: str, **kw) -> dict:
    answer = requests.request(method, f"{API}{path}", timeout=30,
                              headers={"Authorization": f"Bearer {secret(TOKEN_SECRET)}"}, **kw)
    if answer.status_code >= 300:
        raise RenderError(f"DigitalOcean {method} {path}: {answer.status_code} {answer.text[:300]}")
    return answer.json() if answer.content else {}


def price_of(size: str) -> float:
    """The monthly price DigitalOcean states for a size; refuses one above the cap."""
    for entry in api("GET", "/sizes?per_page=200")["sizes"]:
        if entry["slug"] == size:
            price = float(entry["price_monthly"])
            if price > MONTHLY_CAP_USD:
                raise RenderError(f"{size} is {price:.0f} US dollars a month, above the cap of {MONTHLY_CAP_USD}")
            return price
    raise RenderError(f"DigitalOcean offers no size {size}")


def find() -> dict | None:
    """The one droplet with this feature's name, with its public address.

    By name, not by tag: the saved token may not make tags.
    """
    found = api("GET", f"/droplets?name={NAME}")["droplets"]
    if len(found) > 1:
        raise RenderError(f"{len(found)} droplets are named {NAME}; there must be one")
    if not found:
        return None
    droplet = found[0]
    droplet["ip"] = next((n["ip_address"] for n in droplet["networks"]["v4"] if n["type"] == "public"), "")
    return droplet


@contextmanager
def private_key() -> Iterator[Path]:
    """The feature's own SSH key in a 0600 temporary file, made and saved on first use."""
    path = resolve_project_root() / "agent" / "secrets" / SSH_SECRET
    with tempfile.TemporaryDirectory(prefix="tour-render-") as folder:
        key = Path(folder) / "key"
        if path.exists():
            key.write_text(path.read_text().strip() + "\n")
            key.chmod(0o600)
        else:
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", NAME, "-f", str(key)], check=True)
            subprocess.run(["reflect", "secret", "put", SSH_SECRET], input=key.read_text(), text=True,
                           check=True, capture_output=True)
        yield key


def register_key() -> int:
    """The id of the public key in DigitalOcean, added when it is not there."""
    with private_key() as key:
        public = subprocess.run(["ssh-keygen", "-y", "-f", str(key)], check=True,
                                capture_output=True, text=True).stdout.strip()
    for entry in api("GET", "/account/keys?per_page=200")["ssh_keys"]:
        if entry["public_key"].split()[:2] == public.split()[:2]:
            return entry["id"]
    return api("POST", "/account/keys", json={"name": NAME, "public_key": public})["ssh_key"]["id"]


def create(size: str) -> int:
    """Create the droplet, tagged for this feature when the token may make tags."""
    body = {"name": NAME, "region": REGION, "size": size, "image": IMAGE, "tags": [TAG],
            "ssh_keys": [register_key()], "ipv6": False, "backups": False, "monitoring": False}
    try:
        return api("POST", "/droplets", json=body)["droplet"]["id"]
    except RenderError as refused:
        if "tag:create" not in str(refused):
            raise
    del body["tags"]
    return api("POST", "/droplets", json=body)["droplet"]["id"]


def destroy(droplet_id: int) -> None:
    api("DELETE", f"/droplets/{droplet_id}")


def known_hosts() -> Path:
    path = resolve_project_root() / "agent" / "runtime" / "state" / "tour" / "render_known_hosts"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


class Server:
    """SSH and copy to the render server with the feature's key."""

    def __init__(self, ip: str, key: Path) -> None:
        self.ip, self.key = ip, key

    def _options(self) -> list[str]:
        return ["-i", str(self.key), "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
                "-o", "StrictHostKeyChecking=accept-new", "-o", f"UserKnownHostsFile={known_hosts()}",
                "-o", "ConnectTimeout=10"]

    def run(self, command: str, *, stdin: str | None = None, timeout: int = 600, check: bool = True) -> str:
        done = subprocess.run(["ssh", *self._options(), f"root@{self.ip}", command], input=stdin,
                              capture_output=True, text=True, timeout=timeout)
        if check and done.returncode != 0:
            raise RenderError(f"on the server, `{command[:80]}` exited {done.returncode}: {done.stderr[-600:]}")
        return done.stdout

    def put(self, local: Path, remote: str) -> None:
        subprocess.run(["scp", "-q", "-r", *self._options(), str(local), f"root@{self.ip}:{remote}"],
                       check=True, timeout=600)

    def get(self, remote: str, local: Path) -> None:
        subprocess.run(["scp", "-q", *self._options(), f"root@{self.ip}:{remote}", str(local)],
                       check=True, timeout=600)

    def wait(self, timeout_s: int = 240) -> None:
        end = time.monotonic() + timeout_s
        while True:
            try:
                self.run("true", timeout=20)
                return
            except (RenderError, subprocess.TimeoutExpired):
                if time.monotonic() >= end:
                    raise RenderError(f"no SSH answer from the server after {timeout_s} s") from None
                time.sleep(5)
