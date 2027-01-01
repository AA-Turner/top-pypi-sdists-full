#!/usr/bin/env python3
"""snapshot_and_destroy.py

Take a snapshot of an already-running benchmark builder droplet, record
the snapshot ID, and tear the droplet down.

Usage:
    python3 snapshot_and_destroy.py <droplet_id> [snap_name]

Arguments:
    droplet_id  Integer droplet ID (e.g. 630342321)
    snap_name   Optional snapshot name. Default: benchmark-box-YYYY-MM-DD

Requires:
    agent/secrets/do-api-token with image:create + image:read permissions.

Writes on success:
    agent/secrets/benchmark-image-id  — the numeric snapshot ID
    agent/runtime/tracks/benchmarks-runner/inbox/…-image-build-complete.md

Run this script after the DO token has been updated with image:create
permission. The droplet must still be alive and cloud-init must be
complete (i.e., /root/.cloud-init-complete must exist).
"""

import sys
import time
import requests
from pathlib import Path

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from agent.lib.roots import instance_root  # noqa: E402

# ------------------------------------------------------------------
# Paths
# ------------------------------------------------------------------
REPO_ROOT = instance_root()
SECRETS_DIR = REPO_ROOT / "agent" / "secrets"
INBOX_DIR = (
    REPO_ROOT / "agent" / "runtime" / "tracks" / "benchmarks-runner" / "inbox"
)
LOG_FILE = (
    REPO_ROOT
    / "agent"
    / "runtime"
    / "tracks"
    / "benchmarks-runner"
    / "state"
    / "snapshot-destroy.log"
)

# Started as `python3 <path>`, so the repo root is not on the path by itself.
sys.path.insert(0, str(REPO_ROOT))
from agent.lib.inbox_write import write_message_file  # noqa: E402

DO_API_BASE = "https://api.digitalocean.com/v2"
REGION = "nyc1"
SIZE   = "s-2vcpu-4gb"


def log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: snapshot_and_destroy.py <droplet_id> [snap_name]")
        sys.exit(1)

    droplet_id = int(sys.argv[1])
    today = time.strftime("%Y-%m-%d", time.gmtime())
    snap_name = sys.argv[2] if len(sys.argv) > 2 else f"benchmark-box-{today}"

    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    INBOX_DIR.mkdir(parents=True, exist_ok=True)

    token_path = SECRETS_DIR / "do-api-token"
    if not token_path.exists():
        log("ERROR: agent/secrets/do-api-token not found")
        sys.exit(1)
    token = token_path.read_text().strip()
    h = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # Verify droplet is alive
    log(f"Checking droplet {droplet_id}...")
    r = requests.get(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)
    if r.status_code == 404:
        log(f"ERROR: droplet {droplet_id} not found (already destroyed?)")
        sys.exit(1)
    r.raise_for_status()
    status = r.json()["droplet"]["status"]
    ip = r.json()["droplet"]["networks"]["v4"][0]["ip_address"] if r.json()["droplet"]["networks"]["v4"] else "unknown"
    log(f"Droplet {droplet_id} is {status} at {ip}")

    # Request snapshot
    log(f"Requesting snapshot '{snap_name}'...")
    resp = requests.post(
        f"{DO_API_BASE}/droplets/{droplet_id}/actions",
        json={"type": "snapshot", "name": snap_name},
        headers=h,
        timeout=30,
    )
    if resp.status_code == 403:
        log(f"FATAL: 403 Forbidden — {resp.json().get('message', 'no message')}")
        log("The DO token still lacks image:create permission. Update it first.")
        sys.exit(1)
    resp.raise_for_status()
    action_id = resp.json()["action"]["id"]
    log(f"Snapshot action started: action_id={action_id}")

    # Poll snapshot action (up to 30 min)
    log("Polling snapshot action to complete (up to 30 min)...")
    deadline = time.time() + 1800
    snap_done = False
    while time.time() < deadline:
        time.sleep(30)
        r2 = requests.get(f"{DO_API_BASE}/actions/{action_id}", headers=h, timeout=30)
        status2 = r2.json()["action"]["status"]
        log(f"  Snapshot status: {status2}")
        if status2 == "completed":
            snap_done = True
            break
        elif status2 == "errored":
            log("ERROR: snapshot action errored!")
            sys.exit(1)

    if not snap_done:
        log("ERROR: snapshot action timed out at 30 min")
        sys.exit(1)

    # Find the snapshot ID
    r3 = requests.get(
        f"{DO_API_BASE}/snapshots?resource_type=droplet", headers=h, timeout=30
    )
    snaps = r3.json().get("snapshots", [])
    snap_id = None
    for s in snaps:
        if s["name"] == snap_name:
            snap_id = s["id"]
            break

    if not snap_id:
        log(f"ERROR: could not find snapshot named '{snap_name}'")
        log(f"Available snapshots: {[s['name'] for s in snaps]}")
        sys.exit(1)

    log(f"Snapshot created: id={snap_id}")

    # Destroy the droplet
    log(f"Deleting builder droplet {droplet_id}...")
    requests.delete(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)

    deadline2 = time.time() + 120
    while time.time() < deadline2:
        time.sleep(10)
        r4 = requests.get(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)
        if r4.status_code == 404:
            log("Builder droplet deleted successfully.")
            break
    else:
        log("WARNING: droplet delete not confirmed within 2 min (may still be deleting)")

    # Record snapshot ID
    (SECRETS_DIR / "benchmark-image-id").write_text(str(snap_id))
    log(f"Snapshot ID written to agent/secrets/benchmark-image-id: {snap_id}")

    # Write inbox message to benchmarks-runner
    ts_str = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime())
    inbox_path = INBOX_DIR / f"{ts_str}-image-build-complete.md"
    ssh_priv = str(SECRETS_DIR / "benchmark-ssh-key")
    write_message_file(inbox_path, f"""---
from: benchmarks-runner
to: benchmarks-runner
at: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
kind: report
subject: Benchmark image build complete
---
Benchmark box snapshot created successfully.

snapshot_id: {snap_id}
snapshot_name: {snap_name}
region: {REGION}
size: {SIZE}

Set BENCHMARK_IMAGE_ID={snap_id} and BENCHMARK_SSH_KEY_PATH={ssh_priv}
to use this image for benchmark runs.

Snapshot-and-destroy log: agent/runtime/tracks/benchmarks-runner/state/snapshot-destroy.log
""")

    log(f"Done! Inbox message written: {inbox_path.name}")
    log(f"BENCHMARK_IMAGE_ID={snap_id}")


if __name__ == "__main__":
    main()
