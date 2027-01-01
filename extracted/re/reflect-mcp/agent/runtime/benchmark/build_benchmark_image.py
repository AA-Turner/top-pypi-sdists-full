#!/usr/bin/env python3
"""Build the benchmark box snapshot image on DigitalOcean.

Steps:
1. Create a base Ubuntu 22.04 droplet with cloud-init that installs
   Python/Node/git/rsync/uv and injects the benchmark SSH public key.
2. Poll until active.
3. SSH-poll until cloud-init completes (/root/.cloud-init-complete).
4. Run `sync` on the box and switch the droplet off (shutdown, then
   power_off), so the snapshot holds the data of every file. Take a
   snapshot via DO droplet action; none is taken of a box that stays on.
5. Poll until snapshot action completes.
6. Delete the builder droplet.
7. Record snapshot ID to agent/secrets/benchmark-image-id and
   agent/runtime/tracks/benchmarks-runner/state/image-build-state.yaml.
8. Write an inbox message to benchmarks-runner signalling completion.

Variants (``--variant``, default ``default``):
- ``default``: the current box image (snapshot 259757598). Its cloud-init,
  names and files are unchanged; tests/fixtures holds a golden copy.
- ``benchmark-web``: the default image plus Node LTS (24), pnpm through
  corepack, wrangler, Playwright with Chromium and its system packages,
  axe-core for Playwright, a fixed font set and dnsmasq-base (for the DNS
  query log, dns_query_log.py). Recorded under its own names
  (agent/secrets/benchmark-web-image-id, image-build-state-benchmark-web.yaml)
  so the default image id and state file are not overwritten. Design:
  design.advanced-benchmark-suite~c41949b3 sections 2.2 and 7 (unit U2).

Deviations from spec.benchmark-set-and-box~5e14ef5c:
- Region: nyc1 (spec says nyc3, but DO API: s-2vcpu-4gb not available in nyc3)
- No tags: DO API token lacks tag:create permission; name prefix used instead.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

# Started as `python3 <path>`, so the repo root is not on the path by itself.
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from agent.lib.inbox_write import write_message_file  # noqa: E402

try:
    import requests
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "requests", "-q"], check=True)
    import requests

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

REPO_ROOT = Path("/mnt/ext/reflection")
SECRETS_DIR = REPO_ROOT / "agent" / "secrets"
STATE_DIR = REPO_ROOT / "agent" / "runtime" / "tracks" / "benchmarks-runner" / "state"
INBOX_DIR = REPO_ROOT / "agent" / "runtime" / "tracks" / "benchmarks-runner" / "inbox"
LOG_FILE = REPO_ROOT / "agent" / "runtime" / "tracks" / "benchmarks-runner" / "state" / "image-build.log"
# main() creates STATE_DIR and INBOX_DIR; importing this module (tests) writes nothing.

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

DO_API_BASE = "https://api.digitalocean.com/v2"
REGION = "nyc1"          # nyc3 not available for s-2vcpu-4gb
# Builder droplet size, both variants. A snapshot can only start droplets
# whose disk is at least the builder's, so building on the small size keeps
# the snapshot usable for 2vcpu-4gb and 4vcpu-8gb boxes alike.
SIZE = "s-2vcpu-4gb"
UBUNTU_SLUG = "ubuntu-22-04-x64"
SNAP_NAME = f"benchmark-box-{time.strftime('%Y-%m-%d')}"

# Pinned tool versions for the benchmark-web image (npm "latest" on
# 2026-12-19). Change them here only. U3's stage 1 suite uses the
# Playwright and axe-core installed at WEB_TOOLS_DIR.
WEB_NODE_MAJOR = "24"          # LTS line that still ships corepack
WEB_PNPM_VERSION = "12.30.1"
WEB_WRANGLER_VERSION = "4.176.0"
WEB_PLAYWRIGHT_VERSION = "1.66.1"
WEB_AXE_PLAYWRIGHT_VERSION = "4.14.1"
WEB_TOOLS_DIR = "/opt/bench-tools"
WEB_BROWSERS_PATH = "/opt/ms-playwright"
WEB_VERSIONS_FILE = "/etc/benchmark-web-versions"
# Fixed font set so screenshots render the same on every box.
WEB_FONT_PACKAGES = (
    "fontconfig", "fonts-dejavu-core", "fonts-liberation",
    "fonts-noto-core", "fonts-noto-color-emoji",
)


@dataclass(frozen=True)
class ImageVariant:
    """Everything that differs between image variants, in one place."""
    key: str             # --variant value
    snap_prefix: str     # snapshot name is f"{snap_prefix}-{YYYY-MM-DD}"
    builder_name: str    # name of the temporary builder droplet
    image_id_file: str   # file under agent/secrets/ that receives the snapshot id
    state_file: str      # file under STATE_DIR
    log_file: str        # file under STATE_DIR
    image_env: str       # env var the runner sets to the snapshot id
    box_size: str        # droplet size runs on this image should use


VARIANTS: dict[str, ImageVariant] = {
    "default": ImageVariant(
        key="default", snap_prefix="benchmark-box", builder_name="benchmark-box-builder",
        image_id_file="benchmark-image-id", state_file="image-build-state.yaml",
        log_file="image-build.log", image_env="BENCHMARK_IMAGE_ID",
        box_size="s-2vcpu-4gb",
    ),
    "benchmark-web": ImageVariant(
        key="benchmark-web", snap_prefix="benchmark-web", builder_name="benchmark-web-builder",
        image_id_file="benchmark-web-image-id", state_file="image-build-state-benchmark-web.yaml",
        log_file="image-build-benchmark-web.log", image_env="BENCHMARK_WEB_IMAGE_ID",
        # Runner question R1 (provisional): rebuild items need 8 GB.
        box_size="s-4vcpu-8gb",
    ),
}

# Cloud-init pieces. Notes on why each SSH/PAM line exists are in cloud_init().
_CLOUD_INIT_HEAD = """#cloud-config
chpasswd:
  expire: False
  list:
    - root:RANDOM
write_files:
  - path: /root/.ssh/authorized_keys
    content: |
      {ssh_pub}
    permissions: '0600'
    owner: 'root:root'
bootcmd:
  - 'chage -M 99999 -m 0 -I -1 -E -1 root'
runcmd:
"""
_RUN_BASE = (
    "chmod 700 /root/.ssh",
    "chmod 600 /root/.ssh/authorized_keys",
    "chage -M 99999 -m 0 -I -1 -E -1 root",
    "passwd -l root",
    "apt-get update -q",
    "apt-get install -y --no-install-recommends git rsync curl wget build-essential",
)
_RUN_UV = (
    "curl -LsSf https://astral.sh/uv/install.sh | env HOME=/root sh",
    "ln -sf /root/.local/bin/uv /usr/local/bin/uv",
)
_RUN_DONE = ("touch /root/.cloud-init-complete",)


def _run_node(major: str) -> tuple[str, ...]:
    return (
        f"curl -fsSL https://deb.nodesource.com/setup_{major}.x | bash -",
        "apt-get install -y nodejs",
    )


def _run_web_extras() -> tuple[str, ...]:
    npm = "env HOME=/root npm"
    cp = "env HOME=/root COREPACK_ENABLE_DOWNLOAD_PROMPT=0 corepack"
    return (
        "apt-get install -y --no-install-recommends dnsmasq-base "
        + " ".join(WEB_FONT_PACKAGES),
        "fc-cache -f",
        f"{cp} enable",
        f"{cp} install -g pnpm@{WEB_PNPM_VERSION}",
        f"{npm} install -g wrangler@{WEB_WRANGLER_VERSION}",
        f"mkdir -p {WEB_TOOLS_DIR} {WEB_BROWSERS_PATH}",
        f"{npm} install --prefix {WEB_TOOLS_DIR} playwright@{WEB_PLAYWRIGHT_VERSION}"
        f" @axe-core/playwright@{WEB_AXE_PLAYWRIGHT_VERSION}",
        f"env HOME=/root PLAYWRIGHT_BROWSERS_PATH={WEB_BROWSERS_PATH}"
        f" {WEB_TOOLS_DIR}/node_modules/.bin/playwright install --with-deps chromium",
        f"echo PLAYWRIGHT_BROWSERS_PATH={WEB_BROWSERS_PATH} >> /etc/environment",
        # One line per tool, read back on the first real box to confirm the pins.
        "sh -c 'node --version; pnpm --version; wrangler --version;"
        f" {WEB_TOOLS_DIR}/node_modules/.bin/playwright --version;"
        f" dnsmasq --version | head -1' > {WEB_VERSIONS_FILE} 2>&1",
    )


def runcmd(variant: str = "default") -> tuple[str, ...]:
    """The runcmd lines for a variant, in order."""
    if variant == "default":
        return _RUN_BASE + _run_node("20") + _RUN_UV + _RUN_DONE
    if variant == "benchmark-web":
        return _RUN_BASE + _run_node(WEB_NODE_MAJOR) + _RUN_UV + _run_web_extras() + _RUN_DONE
    raise ValueError(f"unknown image variant {variant!r}; known: {sorted(VARIANTS)}")


def cloud_init(ssh_pub: str, variant: str = "default") -> str:
    """The cloud-init user_data for a variant. Pure: no file, no network.

    - Use write_files for SSH key injection (more reliable than runcmd echo
      on some DO images; see pattern.do-ssh-injection~d6e657d9).
    - DO Ubuntu images set root password expiry at droplet creation.
      `passwd -l root` locks the password account but does NOT clear the
      shadow aging fields (sp_max, sp_lstchg).  PAM checks those fields even
      during key-based auth and refuses with "Password change required but no
      TTY available" (rc=1 on SSH) — lesson.do-pam-root-password-expiry~afbfb4aa.
    - Attempts that DO NOT work:
        - `passwd -l root` in runcmd: locks hash but shadow aging untouched
        - `chage ...` in bootcmd list form: fires too late or fails silently
        - write_files /etc/pam.d/sshd override: causes post-auth disconnect
    - FIX: use bootcmd with the SHELL STRING FORM of chage (the list form had
      YAML integer parsing issues: bare `-1` parsed as integer). Also run
      chage again in runcmd after all packages install, and add
      chpasswd: expire: False to clear sp_lstchg too.
    """
    lines = runcmd(variant)
    return _CLOUD_INIT_HEAD.format(ssh_pub=ssh_pub) + "".join(f"  - {ln}\n" for ln in lines)


def log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    line = f"[{ts}] {msg}"
    # Always write to the log file. Only also print to stdout if stdout is NOT
    # the log file (i.e., not in detached/setsid mode). Use Path.resolve() to
    # handle symlinks in the mount path (/mnt/ext may be a symlink).
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")
    try:
        stdout_path = Path(os.readlink(f"/proc/{os.getpid()}/fd/1")).resolve()
        log_resolved = LOG_FILE.resolve()
        if stdout_path != log_resolved:
            print(line, flush=True)
    except (OSError, AttributeError):
        print(line, flush=True)


def headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def wait(seconds: float, msg: str = "") -> None:
    if msg:
        log(f"Waiting {seconds}s — {msg}")
    time.sleep(seconds)


# How long each droplet action gets to switch the box off, in 10 s polls.
SHUTDOWN_POLLS = 18   # graceful "shutdown": 3 minutes
POWER_OFF_POLLS = 9   # hard "power_off": 90 seconds


def switch_off_for_snapshot(droplet_id: int, h: dict, ssh_base: "list[str]") -> bool:
    """Flush the box's disk and switch the droplet off. True once it is off.

    A snapshot of a running droplet holds the disk as it is at that moment,
    without what the kernel has not written yet. The benchmark-web snapshot
    of 2026-12-24 was asked for in the second cloud-init's last step ended:
    287 of the 594 files under /opt/ms-playwright were empty in it,
    /etc/benchmark-web-versions was empty and Chromium did not start
    (lesson.snapshot-of-running-droplet-loses-unwritten-files~f115b8d7).
    So: `sync` over SSH, then a graceful shutdown, then a hard power_off
    if the box is still on. The caller takes no snapshot when this
    returns False.
    """
    try:
        r = subprocess.run(ssh_base + ["sync"], capture_output=True, text=True, timeout=120)
        log(f"sync on the box: rc={r.returncode}")
    except Exception as e:  # noqa: BLE001 - the shutdown below also flushes
        log(f"WARNING: sync over SSH did not run: {e}")
    for action, polls in (("shutdown", SHUTDOWN_POLLS), ("power_off", POWER_OFF_POLLS)):
        log(f"Requesting droplet action '{action}'...")
        try:
            requests.post(f"{DO_API_BASE}/droplets/{droplet_id}/actions",
                          json={"type": action}, headers=h, timeout=30).raise_for_status()
        except Exception as e:  # noqa: BLE001 - try the next action
            log(f"WARNING: action '{action}' was refused: {e}")
            continue
        for _ in range(polls):
            time.sleep(10)
            try:
                d = requests.get(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)
                status = d.json().get("droplet", {}).get("status", "")
            except Exception as e:  # noqa: BLE001 - poll again
                status = f"unknown ({e})"
            if status == "off":
                log(f"Droplet is off after '{action}'.")
                return True
        log(f"Droplet still not off after '{action}' (last status: {status}).")
    return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def parse_args(argv: "list[str] | None" = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Build a benchmark box snapshot image on DigitalOcean.")
    ap.add_argument("--variant", choices=sorted(VARIANTS), default="default",
                    help="image variant (default: the current box image)")
    return ap.parse_args(argv)


def main(argv: "list[str] | None" = None) -> None:
    args = parse_args(argv)
    v = VARIANTS[args.variant]
    global LOG_FILE
    LOG_FILE = STATE_DIR / v.log_file
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    SNAP_NAME = f"{v.snap_prefix}-{time.strftime('%Y-%m-%d')}"
    variant = v.key

    do_token = (SECRETS_DIR / "do-api-token").read_text().strip()
    ssh_pub = (SECRETS_DIR / "benchmark-ssh-key.pub").read_text().strip()
    ssh_priv = str(SECRETS_DIR / "benchmark-ssh-key")

    h = headers(do_token)

    user_data = cloud_init(ssh_pub, variant)

    # ------------------------------------------------------------------
    # Create droplet
    # ------------------------------------------------------------------
    log(f"Creating builder droplet (region={REGION}, size={SIZE}, image={UBUNTU_SLUG})")
    resp = requests.post(
        f"{DO_API_BASE}/droplets",
        json={
            "name": v.builder_name,
            "region": REGION,
            "size": SIZE,
            "image": UBUNTU_SLUG,
            "user_data": user_data,
            "monitoring": False,
        },
        headers=h,
        timeout=30,
    )
    resp.raise_for_status()
    droplet_id = resp.json()["droplet"]["id"]
    log(f"Droplet created: id={droplet_id}")

    # Save state so we can clean up on crash
    state_file = STATE_DIR / v.state_file
    with open(state_file, "w") as f:
        f.write(f"droplet_id: {droplet_id}\n")
        f.write(f"started_at: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")
        f.write(f"status: provisioning\n")
        f.write(f"snap_name: {SNAP_NAME}\n")

    # ------------------------------------------------------------------
    # Poll until active
    # ------------------------------------------------------------------
    log("Polling until droplet is active...")
    deadline = time.time() + 300  # 5 minutes
    ip: str = ""
    while time.time() < deadline:
        r = requests.get(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)
        d = r.json()["droplet"]
        if d["status"] == "active":
            for net in d.get("networks", {}).get("v4", []):
                if net.get("type") == "public":
                    ip = net["ip_address"]
                    break
            if ip:
                break
        log(f"  status={d['status']}, waiting 15s...")
        time.sleep(15)

    if not ip:
        log("ERROR: droplet did not become active within 5 minutes")
        sys.exit(1)

    log(f"Droplet active at {ip}")
    with open(state_file, "a") as f:
        f.write(f"ip: {ip}\n")
        f.write(f"status: waiting_cloud_init\n")

    # ------------------------------------------------------------------
    # Wait for cloud-init to complete (poll SSH)
    # ------------------------------------------------------------------
    log("Polling SSH until cloud-init completes (up to 45 min)...")
    ssh_opts = [
        "-o", "StrictHostKeyChecking=no",
        "-o", "ConnectTimeout=10",
        "-o", "BatchMode=yes",
        "-i", ssh_priv,
    ]
    deadline = time.time() + 2700  # 45 minutes (apt-get + node + uv can take 30+ min)
    cloud_init_done = False

    # Wait 90s before the first SSH poll. This gives cloud_config_modules
    # (including chpasswd) time to run so the PAM expiry is cleared before
    # we first attempt a connection.  Subsequent polls stay at 30s.
    first_poll = True
    while time.time() < deadline:
        time.sleep(90 if first_poll else 30)
        first_poll = False
        try:
            result = subprocess.run(
                ["ssh"] + ssh_opts + [f"root@{ip}",
                    "test -f /root/.cloud-init-complete && echo done || "
                    "cloud-init status 2>&1 | head -3; echo NOT_DONE"],
                capture_output=True,
                text=True,
                timeout=20,
            )
            rc = result.returncode
            stdout_text = result.stdout
            stderr_text = result.stderr
            combined = stdout_text + stderr_text

            # Hard fail on PAM expiry — means bootcmd fix did not take effect.
            # These strings appear in stderr with BatchMode=yes.
            pam_markers = [
                "password has expired",
                "Password change required",
                "AUTHTOK_EXPIRED",
            ]
            if any(m.lower() in combined.lower() for m in pam_markers):
                log(f"FATAL: PAM expiry detected during SSH check (rc={rc}).")
                log(f"  stderr: {stderr_text.strip()!r}")
                log(f"  stdout: {stdout_text.strip()!r}")
                log("  Destroying droplet and aborting — fix bootcmd chage in cloud-init.")
                try:
                    requests.delete(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)
                    log(f"  Droplet {droplet_id} deletion requested.")
                except Exception as ex:
                    log(f"  WARNING: could not delete droplet: {ex}")
                ts_str = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime())
                inbox_path = INBOX_DIR / f"{ts_str}-image-build-failed.md"
                write_message_file(inbox_path, f"""---
from: benchmarks-runner
to: benchmarks-runner
at: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
kind: report
subject: Benchmark image build FAILED — PAM expiry still blocking SSH
---
PAM root password expiry is still blocking SSH even after the bootcmd chage fix.

SSH stderr: {stderr_text.strip()!r}

The chage command in bootcmd may have run too late, or the DO image has a
different PAM configuration. See {v.log_file}.

Droplet {droplet_id} at {ip} deletion was requested.
""")
                log(f"  Failure inbox message written: {inbox_path.name}")
                sys.exit(1)

            if rc == 0 and "done" in stdout_text:
                log("Cloud-init complete!")
                cloud_init_done = True
                break
            else:
                # Log stdout (contains cloud-init status when file not present yet)
                status_lines = [
                    ln.strip() for ln in stdout_text.splitlines()
                    if ln.strip() and "NOT_DONE" not in ln
                ]
                status_summary = "; ".join(status_lines[:3]) if status_lines else ""
                if stderr_text.strip():
                    log(f"  SSH check: rc={rc}, stderr={stderr_text.strip()!r}")
                elif status_summary:
                    log(f"  SSH check: rc={rc}, ci-status: {status_summary}")
                else:
                    log(f"  SSH check: rc={rc}, not ready yet")
        except Exception as e:
            log(f"  SSH not reachable yet: {e}")

    if not cloud_init_done:
        log("ERROR: cloud-init did not complete within 45 minutes. Destroying droplet.")
        try:
            requests.delete(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)
            log(f"Droplet {droplet_id} deletion requested.")
        except Exception as e:
            log(f"WARNING: could not delete droplet {droplet_id}: {e}")
        # Write failure inbox message so the wake doesn't block forever.
        ts_str = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime())
        inbox_path = INBOX_DIR / f"{ts_str}-image-build-failed.md"
        write_message_file(inbox_path, f"""---
from: benchmarks-runner
to: benchmarks-runner
at: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
kind: report
subject: Benchmark image build FAILED — SSH timeout
---
Image build failed. Cloud-init did not complete within 45 minutes.

Droplet {droplet_id} at {ip} was destroyed.

Likely cause: cloud-init hang, SSH connectivity issue, or cloud-init
error. See {v.log_file} for last SSH check return codes.

You need to investigate and re-launch build_benchmark_image.py.
""")
        log(f"Failure inbox message written: {inbox_path.name}")
        sys.exit(1)

    # ------------------------------------------------------------------
    # Switch the box off, so the snapshot holds every file's data
    # ------------------------------------------------------------------
    with open(state_file, "a") as f:
        f.write("status: switching_off\n")
    if not switch_off_for_snapshot(droplet_id, h, ["ssh"] + ssh_opts + [f"root@{ip}"]):
        log("ERROR: the builder droplet did not switch off. No snapshot taken. Destroying droplet.")
        try:
            requests.delete(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)
            log(f"Droplet {droplet_id} deletion requested.")
        except Exception as e:
            log(f"WARNING: could not delete droplet {droplet_id}: {e}")
        ts_str = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime())
        inbox_path = INBOX_DIR / f"{ts_str}-image-build-failed.md"
        write_message_file(inbox_path, f"""---
from: benchmarks-runner
to: benchmarks-runner
at: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
kind: report
subject: Benchmark image build FAILED — builder droplet did not switch off
---
Image build failed. Cloud-init completed, but the builder droplet did not
switch off after a shutdown and a power_off action, and a snapshot of a
running droplet can lack the data of its newest files. No snapshot was
taken and no image id was written.

Deletion of droplet {droplet_id} at {ip} was requested. Check that it is gone.
See {v.log_file}.
""")
        log(f"Failure inbox message written: {inbox_path.name}")
        sys.exit(1)

    # ------------------------------------------------------------------
    # Take snapshot
    # ------------------------------------------------------------------
    log(f"Requesting snapshot '{SNAP_NAME}'...")
    resp = requests.post(
        f"{DO_API_BASE}/droplets/{droplet_id}/actions",
        json={"type": "snapshot", "name": SNAP_NAME},
        headers=h,
        timeout=30,
    )
    resp.raise_for_status()
    action_id = resp.json()["action"]["id"]
    log(f"Snapshot action started: action_id={action_id}")

    with open(state_file, "a") as f:
        f.write(f"snapshot_action_id: {action_id}\n")
        f.write(f"status: snapshotting\n")

    # ------------------------------------------------------------------
    # Poll for snapshot action to complete
    # ------------------------------------------------------------------
    log("Polling snapshot action to complete (up to 30 min)...")
    deadline = time.time() + 1800
    snap_done = False
    while time.time() < deadline:
        time.sleep(30)
        r = requests.get(f"{DO_API_BASE}/actions/{action_id}", headers=h, timeout=30)
        status = r.json()["action"]["status"]
        log(f"  Snapshot status: {status}")
        if status == "completed":
            snap_done = True
            break
        elif status == "errored":
            log("ERROR: snapshot action errored!")
            sys.exit(1)

    if not snap_done:
        log("ERROR: snapshot action timed out at 30 min")
        sys.exit(1)

    # ------------------------------------------------------------------
    # Find the snapshot ID
    # ------------------------------------------------------------------
    r = requests.get(f"{DO_API_BASE}/snapshots?resource_type=droplet", headers=h, timeout=30)
    snaps = r.json().get("snapshots", [])
    snap_id = None
    for s in snaps:
        if s["name"] == SNAP_NAME:
            snap_id = s["id"]
            break

    if not snap_id:
        log(f"ERROR: could not find snapshot named '{SNAP_NAME}'")
        log(f"Available snapshots: {[s['name'] for s in snaps]}")
        sys.exit(1)

    log(f"Snapshot created: id={snap_id}")

    # ------------------------------------------------------------------
    # Delete the builder droplet
    # ------------------------------------------------------------------
    log(f"Deleting builder droplet {droplet_id}...")
    requests.delete(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)

    # Poll for destruction (up to 2 min)
    deadline2 = time.time() + 120
    while time.time() < deadline2:
        time.sleep(10)
        r2 = requests.get(f"{DO_API_BASE}/droplets/{droplet_id}", headers=h, timeout=30)
        if r2.status_code == 404:
            log("Builder droplet deleted successfully.")
            break
    else:
        log("WARNING: builder droplet delete not confirmed within 2 min (may still be deleting)")

    # ------------------------------------------------------------------
    # Record snapshot ID
    # ------------------------------------------------------------------
    (SECRETS_DIR / v.image_id_file).write_text(str(snap_id))
    log(f"Snapshot ID written to agent/secrets/{v.image_id_file}: {snap_id}")

    with open(state_file, "a") as f:
        f.write(f"snapshot_id: {snap_id}\n")
        f.write(f"status: complete\n")
        f.write(f"completed_at: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\n")

    # ------------------------------------------------------------------
    # Write inbox message to benchmarks-runner
    # ------------------------------------------------------------------
    ts_str = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime())
    inbox_path = INBOX_DIR / f"{ts_str}-image-build-complete.md"
    write_message_file(inbox_path, f"""---
from: benchmarks-runner
to: benchmarks-runner
at: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
kind: report
subject: Benchmark image build complete
---
Benchmark box snapshot created successfully.

snapshot_id: {snap_id}
snapshot_name: {SNAP_NAME}
region: {REGION}
size: {SIZE}

Set {v.image_env}={snap_id} and BENCHMARK_SSH_KEY_PATH={ssh_priv}
to use this image for benchmark runs.

Log at: agent/runtime/tracks/benchmarks-runner/state/{v.log_file}
""")

    log(f"Done! Inbox message written: {inbox_path.name}")
    log(f"{v.image_env}={snap_id}")


if __name__ == "__main__":
    main()
