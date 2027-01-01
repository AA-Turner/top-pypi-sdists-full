# @scry.bind impl.bmk6-prov~00000001 spec.benchmark-set-and-box~5e14ef5c#FR5
# <!-- @scry.entry
# id: code.benchmark-run-provisioner~28202ac3
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:digitalocean"
#   - "digitalocean"
#   - "topic:benchmark-box"
#   - "benchmark-box"
#   - "S-BMK6"
# summary: >
#   S-BMK6 provisioner: creates and tears down DigitalOcean benchmark
#   droplets. Provides provision_box (POST to DO API, poll until active,
#   SSH setup, verify readiness) and teardown_box (DELETE, poll until
#   destroyed, check for leaked droplets). ssh_setup_box copies a git
#   archive of the commit under test (not a clone of the stale public
#   repo), runs uv sync --python 3.12, copies only the benchmark secrets,
#   writes agent/runtime/reflect.env (REFLECT_USE_API=1, the benchmark
#   key, per-wake caps) and loops reflect-dispatch. Injectable _create_fn,
#   _get_fn, _ssh_fn, _verify_fn hooks for testing without live DO or
#   SSH. Also: S-BMK6, bmk6_provisioner, provision_box, teardown_box,
#   ProvisionedBox, ProvisionTimeout, TeardownError, DO API droplet,
#   poll_until_active, ssh_setup_box, verify_readiness, leaked droplets,
#   benchmark-anthropic-key, do-api-token, INV-BMK6-NO-PRODUCTION-SECRETS.
#   make_code_archive builds the box's one folder also after the code split:
#   the box paths of the code repo at the commit under test plus those of
#   the instance at its HEAD (the instance's copy wins for a path both
#   hold); box_roots says which folder is which. Also: two repos, two
#   roots, box_roots, commit not in the code repo, BOX_CODE_PATHS, CS22.
# rationale: >
#   Implements FR5 (DO droplet lifecycle) of S-BMK6. Without this module,
#   the run controller (bmk6_run_controller.py) has no way to provision
#   or destroy benchmark boxes, and S-BMK6 cannot be tested.
# applies: >
#   provisioning a DigitalOcean benchmark droplet, tearing down a
#   benchmark box after a run, testing the provisioner with mocked DO
#   API, checking for leaked benchmark droplets, changing what the box's
#   code archive holds, debugging a commit refused as not in the code repo
# seeded_questions:
#   - "How is a benchmark box provisioned?"
#   - "provision_box benchmark DO droplet"
#   - "What is ProvisionedBox?"
#   - "How does teardown_box work?"
#   - "S-BMK6 provisioner implementation"
#   - "How is the box archive built from the code repo and the instance?"
#   - "commit is not in the code repo benchmark box"
# @scry.entry.end -->
"""S-BMK6 — Benchmark box provisioner and teardown.

Implements spec.benchmark-set-and-box~5e14ef5c FR5 (DO droplet lifecycle).

Public surface:
  ProvisionedBox               — dataclass: droplet_id, ip_address, benchmark_run_id
  ProvisionTimeout             — raised when droplet does not become active in time
  TeardownError                — raised when droplet DELETE poll fails
  provision_box(...)           — create droplet, SSH setup, verify readiness
  teardown_box(...)            — delete droplet, poll until destroyed, check leaks
  BENCHMARK_IMAGE_ID_ENV       — env var name for the benchmark snapshot image ID
  DEFAULT_POLL_INTERVAL_S      — 10 seconds between DO API polls
  DEFAULT_PROVISION_TIMEOUT_S  — 180 seconds (3 minutes) for provision poll
  DEFAULT_DESTROY_TIMEOUT_S    — 120 seconds for destroy poll
  ssh_setup_box                — git archive of the commit, uv sync, reflect.env, dispatcher loop
  box_roots                    — (code repo, instance) the archive is made from
  make_code_archive            — the box's code as one .tar.gz, from one or two repos
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import tarfile
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import requests

from agent.lib import roots

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DO_API_BASE = "https://api.digitalocean.com/v2"
BENCHMARK_IMAGE_ID_ENV = "BENCHMARK_IMAGE_ID"
BENCHMARK_SSH_KEY_PATH_ENV = "BENCHMARK_SSH_KEY_PATH"
BENCHMARK_DROPLET_SIZE = "s-2vcpu-4gb"
# NOTE: spec says nyc3 but DO API confirms s-2vcpu-4gb is not available
# in nyc3 as of 2026-12-13 — using nyc1 (same metro area).
BENCHMARK_DROPLET_REGION = "nyc1"
BENCHMARK_DROPLET_NAME_PREFIX = "benchmark-"
DEFAULT_POLL_INTERVAL_S = 10
DEFAULT_PROVISION_TIMEOUT_S = 180  # 3 minutes
DEFAULT_DESTROY_TIMEOUT_S = 120

# INV-BMK6-NO-PRODUCTION-SECRETS: only these two files are ever
# copied to the box from agent/secrets/.
_ALLOWED_SECRET_NAMES = frozenset(["benchmark-anthropic-key", "benchmark-cf-token"])


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------


@dataclass
class ProvisionedBox:
    """A running benchmark DO droplet."""
    droplet_id: int
    ip_address: str
    benchmark_run_id: str


# ---------------------------------------------------------------------------
# Error types
# ---------------------------------------------------------------------------


class ProvisionTimeout(RuntimeError):
    """CT-BMK6-PROVISION-POLL: droplet did not become active within timeout."""


class TeardownError(RuntimeError):
    """Droplet DELETE API call failed; cleanup required manually."""


# ---------------------------------------------------------------------------
# DO API helpers (injectable for tests)
# ---------------------------------------------------------------------------


def _do_headers(api_token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }


# DO re-applies root password expiry to every new droplet, including ones
# created from our snapshot, so PAM blocks SSH. Shell-string form is
# required for chage (lesson.do-pam-root-password-expiry~afbfb4aa).
BENCHMARK_USER_DATA = """#cloud-config
chpasswd:
  expire: False
  list:
    - root:RANDOM
bootcmd:
  - 'chage -M 99999 -m 0 -I -1 -E -1 root'
runcmd:
  - 'chage -M 99999 -m 0 -I -1 -E -1 root'
  - 'touch /root/.benchmark-boot-complete'
"""


def _do_create_droplet(
    api_token: str,
    benchmark_run_id: str,
    image_id: "int | str",
    name: str = "",
    size: str = BENCHMARK_DROPLET_SIZE,
) -> int:
    """POST /v2/droplets — returns droplet_id (int).

    INV-BMK6-NO-PRODUCTION-SECRETS: only benchmark secrets are on the box.
    NOTE: Tags are omitted — the DO API token lacks tag:create permission.
    Leak detection uses name-prefix filtering instead (BENCHMARK_DROPLET_NAME_PREFIX).
    """
    if not name:
        name = f"benchmark-{benchmark_run_id}"
    payload = {
        "name": name,
        "region": BENCHMARK_DROPLET_REGION,
        "size": size,
        "image": image_id,
        "monitoring": False,
        "user_data": BENCHMARK_USER_DATA,
    }
    resp = requests.post(
        f"{DO_API_BASE}/droplets",
        json=payload,
        headers=_do_headers(api_token),
        timeout=30,
    )
    resp.raise_for_status()
    return int(resp.json()["droplet"]["id"])


def _do_get_droplet(api_token: str, droplet_id: int) -> dict[str, Any]:
    """GET /v2/droplets/{id} — returns {status, ip_address}."""
    resp = requests.get(
        f"{DO_API_BASE}/droplets/{droplet_id}",
        headers=_do_headers(api_token),
        timeout=30,
    )
    resp.raise_for_status()
    droplet = resp.json()["droplet"]
    # Extract IPv4 public address
    ip = ""
    for net in droplet.get("networks", {}).get("v4", []):
        if net.get("type") == "public":
            ip = net.get("ip_address", "")
            break
    return {"status": droplet["status"], "ip_address": ip}


def _do_delete_droplet(api_token: str, droplet_id: int) -> None:
    """DELETE /v2/droplets/{id} — expects 204."""
    resp = requests.delete(
        f"{DO_API_BASE}/droplets/{droplet_id}",
        headers=_do_headers(api_token),
        timeout=30,
    )
    if resp.status_code not in (204, 404):
        resp.raise_for_status()


def _do_list_benchmark_droplets(api_token: str) -> list[int]:
    """GET /v2/droplets — returns IDs of all benchmark-prefixed droplets.

    Name-prefix filtering replaces tag-based filtering because the DO API
    token lacks tag:create permission. All benchmark droplets are named
    with BENCHMARK_DROPLET_NAME_PREFIX ("benchmark-").
    """
    resp = requests.get(
        f"{DO_API_BASE}/droplets",
        headers=_do_headers(api_token),
        timeout=30,
    )
    resp.raise_for_status()
    return [
        d["id"]
        for d in resp.json().get("droplets", [])
        if d.get("name", "").startswith(BENCHMARK_DROPLET_NAME_PREFIX)
    ]


# ---------------------------------------------------------------------------
# Poll helper (pure, injectable for CT-BMK6-PROVISION-POLL)
# ---------------------------------------------------------------------------


def poll_until_active(
    get_droplet_fn: Callable[[int], dict[str, Any]],
    droplet_id: int,
    timeout_s: float = DEFAULT_PROVISION_TIMEOUT_S,
    interval_s: float = DEFAULT_POLL_INTERVAL_S,
) -> str:
    """FR5: poll until droplet status=active and ip_address non-empty.

    Returns the IPv4 address. Raises ProvisionTimeout if not active
    within timeout_s seconds.
    """
    deadline = time.monotonic() + timeout_s
    while True:
        info = get_droplet_fn(droplet_id)
        if info.get("status") == "active" and info.get("ip_address"):
            return info["ip_address"]
        if time.monotonic() >= deadline:
            raise ProvisionTimeout(
                f"INV-BMK6-PROVISION: droplet {droplet_id} did not become "
                f"active within {timeout_s}s"
            )
        time.sleep(interval_s)


def poll_until_destroyed(
    get_droplet_fn: Callable[[int], "dict[str, Any] | None"],
    droplet_id: int,
    timeout_s: float = DEFAULT_DESTROY_TIMEOUT_S,
    interval_s: float = DEFAULT_POLL_INTERVAL_S,
) -> None:
    """Poll until droplet is gone (404 → returns None from get_fn).

    Raises TeardownError on timeout.
    """
    deadline = time.monotonic() + timeout_s
    while True:
        info = get_droplet_fn(droplet_id)
        if info is None:
            return  # destroyed
        if time.monotonic() >= deadline:
            raise TeardownError(
                f"INV-BMK6-TEARDOWN: droplet {droplet_id} not confirmed "
                f"destroyed within {timeout_s}s"
            )
        time.sleep(interval_s)


# ---------------------------------------------------------------------------
# SSH helpers (injectable for tests)
# ---------------------------------------------------------------------------


def _get_ssh_key_args() -> list[str]:
    """Return -i <path> SSH args if BENCHMARK_SSH_KEY_PATH is set."""
    key_path = os.environ.get(BENCHMARK_SSH_KEY_PATH_ENV, "")
    if key_path and os.path.exists(key_path):
        return ["-i", key_path]
    return []


def _ssh_run(ip: str, cmd: str, timeout: int = 120) -> str:
    """Run a command on the box via SSH. Returns stdout. Raises on failure.

    Uses BENCHMARK_SSH_KEY_PATH env var for the private key if set.
    """
    result = subprocess.run(
        [
            "ssh",
            "-o", "StrictHostKeyChecking=no",
            "-o", "ConnectTimeout=15",
        ] + _get_ssh_key_args() + [
            f"root@{ip}",
            cmd,
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"SSH command failed (rc={result.returncode}): {cmd!r}\n"
            f"stderr: {result.stderr.strip()}"
        )
    return result.stdout


def _scp_file(local_path: str, ip: str, remote_path: str, timeout: int = 30) -> None:
    """Copy a local file to the box via SCP.

    Uses BENCHMARK_SSH_KEY_PATH env var for the private key if set.
    """
    result = subprocess.run(
        [
            "scp",
            "-o", "StrictHostKeyChecking=no",
            "-o", "ConnectTimeout=15",
        ] + _get_ssh_key_args() + [
            local_path,
            f"root@{ip}:{remote_path}",
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"SCP failed (rc={result.returncode}): {local_path!r}\n"
            f"stderr: {result.stderr.strip()}"
        )


# The code a wake needs on the box, taken from the commit under test with
# `git archive`. The public GitHub clone it replaced was last pushed
# 2026-09-16 and lacks current code (lesson.benchmark-box-three-setup-gaps).
BOX_CODE_PATHS = (
    "agent/runtime", "agent/lib", "agent/cli", "agent/mcp", "agent/includes",
    "agent/design/reflection.md", "bin", "pyproject.toml", "uv.lock", "README.md",
    "wake.md", "principles.md", "principles.extended.md", "authority.md",
    "protocol.md", "concept.md", "CLAUDE.md",
)
# Never shipped: other tracks' state and mail, wake transcripts, run results
# (benchmark-runs and benchmarks: lean-ask transcripts and context-size probes
# name real products), the hidden checks of the S-BMK items (benchmark-items),
# report-watch, whose tracked digest.md names a real product an advanced item
# renames (design.advanced-benchmark-suite~c41949b3, 1.6), and
# hypermock_theme.py, whose product alias maps name the real product
# rebuild-quillmere renames (an allow would hand the box that name; the
# `reflect hypermock` CLI imports it lazily, so a box loses that one command,
# not wake boot). agent/benchmark-private is not under any BOX_CODE_PATHS
# entry, so it never ships either. box_archive_check.py scans the archive's
# content for the leaks this list has not caught yet.
BOX_CODE_EXCLUDES = (
    "agent/runtime/tracks", "agent/runtime/wakes", "agent/runtime/benchmark-runs",
    "agent/runtime/state", "agent/runtime/benchmark-items", "agent/runtime/report-watch",
    "agent/runtime/benchmarks", "agent/lib/hypermock_theme.py",
)
BOX_PYTHON = "3.12"  # uv picks 3.15 by default, which fails building cffi
BOX_ROOT = "/reflect"
BOX_ENV_PATH = f"{BOX_ROOT}/agent/runtime/reflect.env"
BOX_WAKE_MAX_USD = "3.0"
BOX_WAKE_MAX_TURNS = "60"


def _git(project_root: Path, *args: str, timeout: int = 120) -> str:
    r = subprocess.run(["git", "-C", str(project_root), *args],
                       capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed (rc={r.returncode}): {r.stderr.strip()}")
    return r.stdout


def box_code_pathspecs(project_root: Path, commit_sha: str) -> list[str]:
    """The pathspecs for git archive: BOX_CODE_PATHS present at the commit,
    then the excludes."""
    present = set(_git(project_root, "ls-tree", "--name-only", commit_sha).split())
    present |= {p for p in BOX_CODE_PATHS if "/" in p}
    keep = [p for p in BOX_CODE_PATHS if p.split("/")[0] in present]
    if not keep:
        raise RuntimeError(f"commit {commit_sha} holds none of the box code paths")
    return keep + [f":(exclude){x}" for x in BOX_CODE_EXCLUDES]


def _tracks(folder: Path, path: str) -> bool:
    """Whether the HEAD of the repository at folder tracks path."""
    try:
        return bool(_git(folder, "ls-tree", "--name-only", "HEAD", "--", path).strip())
    except (RuntimeError, OSError):
        return False


def box_roots(project_root: Path) -> tuple[Path, Path]:
    """(code repo, instance) the box's files come from, given either one.

    The two are project_root itself while it holds both. After the code
    split the instance tracks no agent/lib and the code repo no wake.md:
    for an instance the code repo is roots.code_root(), and for a code
    repo (reflect-publish's release worktree) the instance is
    REFLECT_INSTANCE_ROOT, else roots.instance_root().
    """
    folder = Path(project_root).resolve()
    has_code, has_records = _tracks(folder, "agent/lib"), _tracks(folder, "wake.md")
    if has_code == has_records:  # one folder, or neither (git says why below)
        return folder, folder
    if has_records:
        code, instance = roots.code_root(), folder
        if not _tracks(code, "agent/lib"):
            raise RuntimeError(f"{folder} holds no code and {code} is not a code repo")
        return code, instance
    named = os.environ.get("REFLECT_INSTANCE_ROOT", "").strip()
    instance = Path(named).resolve() if named else roots.instance_root()
    if not _tracks(instance, "wake.md"):
        raise RuntimeError(f"{folder} holds no instance files and {instance} is not an instance")
    return folder, instance


def _commit_in(repo: Path, commit_sha: str) -> str:
    """The full id of commit_sha in the code repo; an error when it is not one."""
    try:
        return _git(repo, "rev-parse", "--verify", "--quiet", "--end-of-options",
                    f"{commit_sha}^{{commit}}").strip()
    except RuntimeError:
        raise RuntimeError(f"commit {commit_sha} is not in the code repo {repo}") from None


def _merge_tars(parts: list[Path], dest: Path) -> None:
    """One .tar.gz of the tars in parts; the first that holds a path gives it."""
    seen: set[str] = set()
    with tarfile.open(dest, "w:gz") as out:
        for part in parts:
            with tarfile.open(part) as tf:
                for member in tf:
                    if member.name in seen:
                        continue
                    seen.add(member.name)
                    member.pax_headers = {}  # git's per-archive commit comment
                    out.addfile(member, tf.extractfile(member) if member.isreg() else None)


def _two_repo_archive(code: Path, instance: Path, commit_sha: str, dest: Path) -> None:
    """The box paths of the code repo at commit_sha and of the instance at its
    HEAD, as one archive. A path both hold is the instance's copy."""
    repos = [(instance, _commit_in(instance, "HEAD")), (code, _commit_in(code, commit_sha))]
    present = [set(_git(repo, "ls-tree", "--name-only", sha, "--", *BOX_CODE_PATHS).split())
               for repo, sha in repos]
    missing = [p for p in BOX_CODE_PATHS if "/" in p and not any(p in have for have in present)]
    if missing or not present[1]:
        raise RuntimeError(f"commit {commit_sha} of {code} with {instance} lacks box code "
                           f"paths: {', '.join(missing) or 'the code repo holds none'}")
    with tempfile.TemporaryDirectory(prefix="bmk-two-repos-") as tmp:
        parts = []
        for i, ((repo, sha), have) in enumerate(zip(repos, present)):
            keep = [p for p in BOX_CODE_PATHS if p in have]
            if not keep:
                continue
            parts.append(Path(tmp) / f"{i}.tar")
            _git(repo, "archive", "--format=tar", "-o", str(parts[-1]), sha, "--", *keep,
                 *(f":(exclude){x}" for x in BOX_CODE_EXCLUDES), timeout=300)
        _merge_tars(parts, dest)


def make_code_archive(project_root: Path, commit_sha: str, dest: Path) -> Path:
    """Write a .tar.gz of the box code at commit_sha to dest.

    commit_sha is a commit of the code repo. With the code and the instance
    in two repos, the instance's files are taken at its HEAD.
    """
    code, instance = box_roots(project_root)
    if code != instance:
        _two_repo_archive(code, instance, commit_sha, dest)
        return dest
    specs = box_code_pathspecs(code, commit_sha)
    _git(code, "archive", "--format=tar.gz", "-o", str(dest), commit_sha, "--", *specs,
         timeout=300)
    return dest


def box_env_text(benchmark_anthropic_key: str, wake_max_usd: "float | None" = None) -> str:
    """The box's agent/runtime/reflect.env: the API key scheme (the default,
    a local OAuth proxy, is not on the box) and per-wake caps. wake_max_usd
    replaces BOX_WAKE_MAX_USD when given (a rebuild run sets it per run)."""
    key = benchmark_anthropic_key.strip()
    if not key or "\n" in key:
        raise ValueError("benchmark Anthropic key is empty or has more than one line")
    if wake_max_usd is not None and not float(wake_max_usd) > 0:
        raise ValueError(f"wake_max_usd must be above 0, got {wake_max_usd!r}")
    usd = BOX_WAKE_MAX_USD if wake_max_usd is None else f"{float(wake_max_usd):g}"
    return (
        "REFLECT_USE_API=1\n"
        f"ANTHROPIC_API_KEY={key}\n"
        f"REFLECT_WAKE_MAX_USD_BUDGET={usd}\n"
        f"REFLECT_WAKE_MAX_TURNS={BOX_WAKE_MAX_TURNS}\n"
    )


def ssh_setup_box(
    ip: str,
    commit_sha: str,
    benchmark_anthropic_key: str,
    benchmark_cf_token: "str | None",
    project_root: "Path | None" = None,
    *,
    wake_max_usd: "float | None" = None,
    _ssh_fn: "Callable[[str, str, int], str] | None" = None,
    _scp_fn: "Callable[[str, str, str, int], None] | None" = None,
    _archive_fn: "Callable[[Path, str, Path], Path] | None" = None,
) -> None:
    """FR5 SSH setup: put the code at commit_sha on the box, install it,
    copy the benchmark secrets, write reflect.env, start the dispatcher.

    The code goes as an archive of the commit (make_code_archive), copied
    by scp and committed on the box as a baseline so a worker's own commits
    show as a diff.

    INV-BMK6-NO-PRODUCTION-SECRETS: only benchmark-anthropic-key and
    benchmark-cf-token are copied, and reflect.env holds only the
    benchmark key. Caller must not pass production secrets.
    """
    ssh = _ssh_fn or _ssh_run
    scp = _scp_fn or _scp_file
    archive = _archive_fn or make_code_archive
    if project_root is None:
        from agent.lib.root import resolve_project_root
        project_root = resolve_project_root()
    env_text = box_env_text(benchmark_anthropic_key, wake_max_usd)

    # Code at the commit under test
    with tempfile.TemporaryDirectory(prefix="bmk-code-") as tmp:
        tar = archive(Path(project_root), commit_sha, Path(tmp) / "reflect-code.tar.gz")
        scp(str(tar), ip, "/tmp/reflect-code.tar.gz", 300)
    ssh(ip, f"rm -rf {BOX_ROOT} && mkdir -p {BOX_ROOT} && "
            f"tar -xzf /tmp/reflect-code.tar.gz -C {BOX_ROOT} && rm -f /tmp/reflect-code.tar.gz", 120)
    ssh(ip, f"cd {BOX_ROOT} && git init -q && git add -A && "
            "git -c user.name=benchmark -c user.email=benchmark@reflect.invalid "
            f"commit -qm 'baseline {commit_sha}'", 120)
    ssh(ip, f"cd {BOX_ROOT} && uv sync --python {BOX_PYTHON}", 900)

    # Create secrets directory
    ssh(ip, f"mkdir -p {BOX_ROOT}/agent/secrets", 15)

    # Copy only allowed secrets (INV-BMK6-NO-PRODUCTION-SECRETS)
    with _temp_secret_file(benchmark_anthropic_key) as tmp_path:
        scp(tmp_path, ip, f"{BOX_ROOT}/agent/secrets/benchmark-anthropic-key", 30)

    if benchmark_cf_token is not None:
        with _temp_secret_file(benchmark_cf_token) as tmp_path:
            scp(tmp_path, ip, f"{BOX_ROOT}/agent/secrets/benchmark-cf-token", 30)

    # reflect.env: API key scheme + per-wake caps
    with _temp_secret_file(env_text) as tmp_path:
        scp(tmp_path, ip, BOX_ENV_PATH, 30)
    ssh(ip, f"chmod 600 {BOX_ENV_PATH} {BOX_ROOT}/agent/secrets/*", 15)

    # scry is not a reflect-mcp dependency; init it only where the image has it.
    ssh(ip, f"cd {BOX_ROOT} && if command -v scry >/dev/null; then scry init @local; "
            "else echo 'scry not installed on box'; fi", 60)
    # reflect-dispatch runs one tick and exits (cron runs it each minute
    # on the main box); the box has no cron entry, so loop it.
    ssh(ip, f"cd {BOX_ROOT} && nohup sh -c 'while true; do uv run --python {BOX_PYTHON} "
            "reflect-dispatch; sleep 60; done' >/var/log/reflect-dispatch.log 2>&1 &", 30)


def verify_box_readiness(
    ip: str,
    *,
    _ssh_fn: "Callable[[str, str, int], str] | None" = None,
) -> bool:
    """FR5: verify reflect wake list returns without error."""
    ssh = _ssh_fn or _ssh_run
    try:
        ssh(ip, f"cd {BOX_ROOT} && uv run --python {BOX_PYTHON} reflect wake list", 60)
        return True
    except RuntimeError:
        return False


# ---------------------------------------------------------------------------
# Context manager for temp secret file
# ---------------------------------------------------------------------------

@contextlib.contextmanager
def _temp_secret_file(content: str):
    """Write content to a temp file; yield the path; clean up."""
    with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".secret") as f:
        f.write(content)
        tmp_path = f.name
    try:
        yield tmp_path
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def provision_box(
    benchmark_run_id: str,
    commit_sha: str,
    do_api_token: str,
    benchmark_anthropic_key: str,
    benchmark_cf_token: "str | None" = None,
    project_root: "Path | None" = None,
    image_id: "int | str | None" = None,
    *,
    size: "str | None" = None,
    wake_max_usd: "float | None" = None,
    _create_fn: "Callable | None" = None,
    _get_fn: "Callable | None" = None,
    _ssh_fn: "Callable | None" = None,
    _verify_fn: "Callable | None" = None,
) -> ProvisionedBox:
    """FR5: provision a benchmark box end-to-end.

    1. Create droplet from benchmark image (or image_id).
    2. Poll until active (ProvisionTimeout on 3-min timeout).
    3. SSH setup: git archive of the commit, uv sync, secrets, reflect.env,
       dispatcher loop.
    4. Verify readiness: reflect wake list.

    size picks the droplet size (default BENCHMARK_DROPLET_SIZE; rebuild
    items pass the benchmark-web variant's box_size). wake_max_usd sets
    REFLECT_WAKE_MAX_USD_BUDGET in the box's reflect.env.

    Returns a ProvisionedBox.
    """
    if image_id is None:
        image_id = os.environ.get(BENCHMARK_IMAGE_ID_ENV, "")
        if not image_id:
            raise ValueError(
                f"No benchmark image ID provided. Set {BENCHMARK_IMAGE_ID_ENV} "
                "env var or pass image_id= to provision_box()."
            )

    create_fn = _create_fn or (
        lambda run_id, img: _do_create_droplet(
            do_api_token, run_id, img, size=size or BENCHMARK_DROPLET_SIZE)
    )
    get_fn = _get_fn or (lambda did: _do_get_droplet(do_api_token, did))

    droplet_id = create_fn(benchmark_run_id, image_id)

    ip = poll_until_active(
        get_droplet_fn=get_fn,
        droplet_id=droplet_id,
        timeout_s=DEFAULT_PROVISION_TIMEOUT_S,
        interval_s=DEFAULT_POLL_INTERVAL_S,
    )

    if _ssh_fn is not None:
        # Injected: call with (ip, commit_sha, anthropic_key, cf_token, project_root)
        _ssh_fn(ip, commit_sha, benchmark_anthropic_key, benchmark_cf_token, project_root)
    else:
        ssh_setup_box(
            ip, commit_sha, benchmark_anthropic_key, benchmark_cf_token, project_root,
            wake_max_usd=wake_max_usd,
        )

    if _verify_fn is not None:
        ready = _verify_fn(ip)
    else:
        ready = verify_box_readiness(ip)

    if not ready:
        raise RuntimeError(
            f"Benchmark box {droplet_id} at {ip} failed readiness check "
            "(reflect wake list returned error)"
        )

    return ProvisionedBox(
        droplet_id=droplet_id,
        ip_address=ip,
        benchmark_run_id=benchmark_run_id,
    )


def teardown_box(
    droplet_id: int,
    do_api_token: str,
    *,
    _delete_fn: "Callable | None" = None,
    _get_fn: "Callable | None" = None,
    _list_tagged_fn: "Callable | None" = None,
) -> list[int]:
    """FR5 teardown: DELETE droplet, poll until destroyed, check leaks.

    Returns list of leaked droplet IDs (name prefix 'benchmark-', not the
    current one). Raises TeardownError if destroy poll times out —
    caller should file a manual cleanup task.

    INV-BMK6-TEARDOWN: always called after every run.
    """
    delete_fn = _delete_fn or (lambda did: _do_delete_droplet(do_api_token, did))
    get_fn = _get_fn or (lambda did: _safe_get_droplet(do_api_token, did))
    list_tagged_fn = _list_tagged_fn or (
        lambda _tag: _do_list_benchmark_droplets(do_api_token)
    )

    delete_fn(droplet_id)

    poll_until_destroyed(
        get_droplet_fn=get_fn,
        droplet_id=droplet_id,
        timeout_s=DEFAULT_DESTROY_TIMEOUT_S,
        interval_s=DEFAULT_POLL_INTERVAL_S,
    )

    # Check for leaked droplets from prior failed teardowns (name-prefix filter)
    all_benchmark_ids = list_tagged_fn("benchmark")
    leaked = [did for did in all_benchmark_ids if did != droplet_id]
    return leaked


def _safe_get_droplet(
    api_token: str,
    droplet_id: int,
) -> "dict[str, Any] | None":
    """GET droplet; returns None on 404 (droplet destroyed)."""
    resp = requests.get(
        f"{DO_API_BASE}/droplets/{droplet_id}",
        headers=_do_headers(api_token),
        timeout=30,
    )
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    droplet = resp.json()["droplet"]
    ip = ""
    for net in droplet.get("networks", {}).get("v4", []):
        if net.get("type") == "public":
            ip = net.get("ip_address", "")
            break
    return {"status": droplet["status"], "ip_address": ip}
