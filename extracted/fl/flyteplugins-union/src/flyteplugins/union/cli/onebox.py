"""`flyte start onebox` / `flyte stop onebox`: Union on your machine.

onebox is Self-hosted Base and k3s in one Docker container. `flyte start
selfhosted-base` and `flyte stop selfhosted-base` run the same commands.

One Docker container runs k3s with onebox (the Union v2 control plane and data
plane in one process), its console, and a throwaway Postgres and S3-compatible
store, all preloaded in the image (onebox/deploy/local in unionai/cloud). It
is the local way to try Union; `flyte install onebox` puts it on a Kubernetes
cluster you have.

Add-ons are chosen when the container is created: `--with logs,metrics,image-builder,apps`
(persisted task logs, the Metrics tab, flyte.Image builds, apps), or `--with none`;
the default is logs. A paused or running container keeps the ones it has.

State (runs, the bucket) lives in a Docker volume, so `flyte stop onebox`
(which pauses the container) and `flyte start onebox` keep it;
`flyte stop onebox --delete` removes the container, and `--delete --volume`
the data too.
"""

from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

import rich_click as click
from rich.console import Console

# The onebox image each Union release publishes (ghcr.io/unionai/onebox:<version>,
# from 2026.11.12; also as onebox-local, the only name for earlier versions); latest
# follows the newest release. Pin one with --image.
DEFAULT_IMAGE = "ghcr.io/unionai/onebox:latest"
# Labels on the onebox image (unionai/cloud onebox/deploy/local/build.sh): its version, which onebox
# also reports, and a title that tells it from the k3s base image's own labels.
VERSION_LABEL = "org.opencontainers.image.version"
TITLE_LABEL = "org.opencontainers.image.title"
CONTAINER = "union-onebox"
VOLUME = "union-onebox"
CONSOLE_PORT = 30080
S3_PORT = 30566
# The container's k3s API, published away from 6443 so it can run next to
# `flyte start devbox`.
K8S_PORT = 36443
CONFIG_DIR = Path.home() / ".flyte" / "onebox"
KUBECONFIG = CONFIG_DIR / "kubeconfig"
FLYTE_CONFIG = CONFIG_DIR / "config.yaml"
ORG = "onebox"
# Optional add-ons the image carries (onebox/deploy/local/addons): persisted
# task logs, Prometheus for the Metrics tab, and BuildKit + a registry for
# image builds, Knative Serving for apps and LLM gateways. The container
# applies the ones in ONEBOX_ADDONS at boot.
ADDONS = ("logs", "metrics", "image-builder", "apps")
DEFAULT_ADDONS = ("logs",)
# Union's code in the onebox images and chart is under the Union License.
LICENSE_URL = "https://www.union.ai/licensing/union-license"
ADDONS_LABEL = "ai.union.onebox.addons"
APPLE_SILICON_LABEL = "ai.union.onebox.apple-silicon"
# The organization the data volume's install uses, set when the volume is created: runs, projects and the
# SDK config are all under it, so it never changes for that volume. Volumes from before it have the default.
ORGANIZATION_LABEL = "ai.union.onebox.organization"
# An organization name, as the chart takes it: lowercase letters, digits and inner hyphens.
ORGANIZATION_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
# The first Union release whose onebox image takes ONEBOX_ORGANIZATION. An older image ignores it and runs as
# onebox, while the SDK config would name the other organization.
MIN_ORGANIZATION_VERSION = (2026, 11, 15)
# Flyte's Apple Silicon bridge for this onebox: its own port and state (secret, logs, environments), so it
# runs beside a devbox's bridge.
APPLE_SILICON_PORT = 30091
APPLE_SILICON_STATE = CONFIG_DIR / "apple-silicon"
# What a host-executed workload's environment names onebox by (its pods' tasks endpoint), and where this
# Mac reaches onebox.
APPLE_SILICON_REWRITES = {
    "onebox.onebox.svc.cluster.local:8082": f"127.0.0.1:{CONSOLE_PORT}",
    "onebox.onebox.svc:8082": f"127.0.0.1:{CONSOLE_PORT}",
}

console = Console()


def _docker(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(["docker", *args], capture_output=True, text=True, check=False)
    if check and result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        raise click.ClickException(f"docker {args[0]} failed: {details}")
    return result


def _ensure_docker() -> None:
    if shutil.which("docker") is None:
        raise click.ClickException("Docker is not installed or not on PATH. Install Docker and try again.")
    if _docker("info", check=False).returncode != 0:
        raise click.ClickException("The Docker daemon is not reachable. Start Docker and try again.")


def parse_addons(value: str) -> tuple[str, ...]:
    """`--with` as a sorted tuple of add-ons; "none" is no add-ons."""
    names = {a.strip() for a in value.split(",") if a.strip()}
    if names <= {"none"}:
        return ()
    unknown = names - set(ADDONS) - {"none"}
    if unknown:
        raise click.BadParameter(
            f"unknown add-on(s) {', '.join(sorted(unknown))}; choose from {', '.join(ADDONS)} or none",
            param_hint="--with",
        )
    return tuple(a for a in ADDONS if a in names)


def _container_addons() -> tuple[str, ...] | None:
    """The add-ons the existing container was created with (None: unknown)."""
    r = _docker("inspect", "-f", f'{{{{index .Config.Labels "{ADDONS_LABEL}"}}}}', CONTAINER, check=False)
    if r.returncode != 0 or r.stdout.strip() in ("", "<no value>"):
        return None
    return parse_addons(r.stdout.strip())


def _container_apple_silicon() -> bool | None:
    """Whether the existing container was created with --apple-silicon (None: unknown)."""
    r = _docker("inspect", "-f", f'{{{{index .Config.Labels "{APPLE_SILICON_LABEL}"}}}}', CONTAINER, check=False)
    if r.returncode != 0 or r.stdout.strip() in ("", "<no value>"):
        return None
    return r.stdout.strip() == "true"


def _volume_organization() -> str | None:
    """The organization the data volume's install uses (None without a volume)."""
    r = _docker("volume", "inspect", "-f", f'{{{{index .Labels "{ORGANIZATION_LABEL}"}}}}', VOLUME, check=False)
    if r.returncode != 0:
        return None
    value = r.stdout.strip()
    return ORG if value in ("", "<no value>") else value


def _check_organization(organization: str | None) -> None:
    if organization is not None and not ORGANIZATION_RE.match(organization):
        raise click.BadParameter(
            "use lowercase letters, digits and hyphens (not at either end)", param_hint="--organization"
        )


def _image_version(image: str) -> str:
    """The version an onebox image (a reference or an ID) reports: its version label, or its short ID for an
    image built before onebox labelled it (whose version label is the k3s base image's). Empty if unknown."""
    r = _docker(
        "image",
        "inspect",
        "-f",
        f'{{{{index .Config.Labels "{TITLE_LABEL}"}}}}|{{{{index .Config.Labels "{VERSION_LABEL}"}}}}|{{{{.Id}}}}',
        image,
        check=False,
    )
    parts = r.stdout.strip().split("|")
    if r.returncode != 0 or len(parts) != 3:
        return ""
    title, version, image_id = parts
    if title == "onebox" and version not in ("", "<no value>"):
        # A build between releases says `git describe`: release/2026.11.13-3-g<commit>.
        return version.removeprefix("release/")
    return f"image {image_id.removeprefix('sha256:')[:12]}" if image_id else ""


def _supports_organization(image: str) -> bool:
    """Whether the onebox image takes an organization other than onebox (from its version label)."""
    m = re.match(r"^(\d{4})\.(\d{1,2})\.(\d+)$", _image_version(image))
    return bool(m) and tuple(int(g) for g in m.groups()) >= MIN_ORGANIZATION_VERSION


def _container_image() -> str:
    """The ID of the image the onebox container runs ("" without a container)."""
    r = _docker("inspect", "-f", "{{.Image}}", CONTAINER, check=False)
    return r.stdout.strip() if r.returncode == 0 else ""


def _apple_silicon_host():
    """flyte's Apple Silicon host helpers, or a clear error where they are missing or too old."""
    try:
        from flyte._internal.apple_silicon import _host
    except ImportError:
        raise click.ClickException("--apple-silicon needs a flyte with Apple Silicon support: upgrade flyte.")
    return _host


def _start_apple_silicon_bridge() -> None:
    """Start (or keep) this onebox's Apple Silicon bridge on the Mac."""
    host = _apple_silicon_host()
    reason = host.apple_silicon_unavailable_reason()
    if reason:
        raise click.ClickException(f"Cannot use Apple Silicon: {reason}")
    APPLE_SILICON_STATE.mkdir(parents=True, exist_ok=True)
    try:
        host.start_bridge(APPLE_SILICON_PORT, state_dir=APPLE_SILICON_STATE, rewrites=APPLE_SILICON_REWRITES)
    except TypeError:
        raise click.ClickException(
            "--apple-silicon needs a flyte whose Apple Silicon bridge takes endpoint rewrites: upgrade flyte."
        )
    except RuntimeError as e:
        raise click.ClickException(f"Failed to start the Apple Silicon bridge: {e}")


def _env(name: str, value: str) -> list[str]:
    """`docker run` arguments setting ONEBOX_<name> in the onebox container."""
    return ["--env", f"ONEBOX_{name}={value}"]


def _apple_silicon_env() -> list[str]:
    """`docker run` arguments that hand the bridge to onebox (onebox/deploy/local/entrypoint.sh)."""
    host = _apple_silicon_host()
    secret = host.load_or_create_secret(APPLE_SILICON_STATE)
    return [
        # Pods reach the Mac at the Docker host gateway; the entrypoint reads its IP from this entry.
        "--add-host",
        "host.docker.internal:host-gateway",
        *_env("APPLE_SILICON_PORT", str(APPLE_SILICON_PORT)),
        *_env("APPLE_SILICON_TOKEN_SECRET", secret),
        *_env("HOST_PLATFORM", host.host_platform()),
    ]


def _stop_apple_silicon_bridge() -> bool:
    try:
        from flyte._internal.apple_silicon import _host
    except ImportError:
        return False
    return _host.stop_bridge(APPLE_SILICON_STATE)


def _state() -> str | None:
    """The container's state (running, paused, exited, ...), or None if there is none."""
    r = _docker("inspect", "-f", "{{.State.Status}}", CONTAINER, check=False)
    return r.stdout.strip() if r.returncode == 0 else None


def _ready(timeout: float = 3.0) -> bool:
    """onebox answers, and its bucket exists (a job creates it after boot)."""
    import urllib.error
    import urllib.request

    for url in (f"http://localhost:{CONSOLE_PORT}/readyz", f"http://localhost:{S3_PORT}/onebox"):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                if r.status != 200:
                    return False
        except (urllib.error.URLError, OSError):
            return False
    return True


def _wait_ready(timeout: int) -> None:
    deadline = time.time() + timeout
    with console.status("Starting Union (k3s, Postgres, the bucket, onebox)...") as status:
        while time.time() < deadline:
            if _ready():
                return
            state = _state()
            if state not in ("running", None):
                raise click.ClickException(f"The onebox container is {state}. See: docker logs {CONTAINER}")
            status.update(f"Starting Union... {int(time.time() + timeout - deadline)}s")
            time.sleep(3)
    raise click.ClickException(
        f"Union was not ready after {timeout}s. See `docker logs {CONTAINER}` and "
        f"`kubectl --kubeconfig {KUBECONFIG} -n onebox get pods`."
    )


def _forget_uploads() -> None:
    """Drop the flyte SDK's cached code-bundle and image entries.

    The SDK remembers what it uploaded and built per endpoint, project and
    domain. A fresh onebox volume has an empty bucket and registry at the same
    endpoint, so those entries would make runs skip uploads that never reached
    it. The keys are hashed, so the tables are cleared for every endpoint; the
    cost elsewhere is one re-upload.
    """
    import sqlite3

    for db in (Path.home() / ".flyte" / "local-cache" / "cache.db", CONFIG_DIR / "local-cache" / "cache.db"):
        if not db.is_file():
            continue
        try:
            with sqlite3.connect(db) as conn:
                for table in ("bundle_cache", "image_cache"):
                    conn.execute(f"DELETE FROM {table}")
        except sqlite3.Error:
            pass  # an older SDK without these tables


def _write_configs(org: str = ORG) -> None:
    """A Flyte config pointing at onebox, and k3s's kubeconfig with its published port.

    127.0.0.1, not localhost: for an endpoint naming localhost the SDK names
    built images localhost:30000/<name> (flyte devbox's registry), and
    onebox's builder adds its own repository in front of that. Image builds
    go to onebox's builder (the image-builder add-on); this machine's Docker
    cannot push to the registry inside the container.
    """
    FLYTE_CONFIG.write_text(
        "admin:\n"
        f"  endpoint: dns:///127.0.0.1:{CONSOLE_PORT}\n"
        "  insecure: true\n"
        "image:\n"
        "  builder: remote\n"
        "task:\n"
        f"  org: {org}\n"
        "  project: flytesnacks\n"
        "  domain: development\n"
    )
    raw = CONFIG_DIR / "kube" / "kubeconfig"
    if raw.exists():
        KUBECONFIG.write_text(raw.read_text().replace("https://127.0.0.1:6443", f"https://127.0.0.1:{K8S_PORT}"))


def _license_line() -> str:
    """The install's license, as onebox reports it; empty for images without one."""
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(f"http://localhost:{CONSOLE_PORT}/onebox/license", timeout=3) as r:
            status = json.load(r)
    except (urllib.error.URLError, OSError, ValueError):
        return ""
    install = status.get("install", "")
    if status.get("state") == "valid":
        until = (status.get("expiresAt") or "")[:10]
        return f"  License:     valid until {until} (install {install})\n"
    note = "read-only until you add a key" if status.get("readOnly") else "not required yet"
    where = f": get one at {status['issueURL']}" if status.get("issueURL") else ""
    return f"  License:     no key, {note} (install {install}){where}\n"


def _print_ready(addons: tuple[str, ...] | None = None) -> None:
    if addons is None:
        addons = _container_addons() or ()
    version = _image_version(_container_image() or "-")
    console.print(
        "[green]Union is running.[/green]\n"
        + (f"  Version:     {version}\n" if version else "")
        + f"  Add-ons:     {', '.join(addons) or 'none'}\n"
        f"  UI:          http://localhost:{CONSOLE_PORT}/v2\n"
        f"  SDK/CLI:     flyte --config {FLYTE_CONFIG} run ...  (or export FLYTECTL_CONFIG={FLYTE_CONFIG})\n"
        f"  Kubernetes:  kubectl --kubeconfig {KUBECONFIG} -n onebox get pods\n"
        f"{_license_line()}"
        f"  Terms:       Union License, {LICENSE_URL}\n"
        f"  Update:      flyte update onebox\n"
        f"  Stop:        flyte stop onebox"
    )


@click.command("onebox")
@click.option("--image", default=DEFAULT_IMAGE, show_default=True, help="The onebox image to run.")
@click.option(
    "--with",
    "with_addons",
    default=None,
    help="Add-ons, comma separated: logs (task logs kept after pods are gone), metrics (Metrics tab), "
    "image-builder (flyte.Image builds), apps (apps and LLM gateways), or none. "
    "Default for a new container: logs.",
)
@click.option(
    "--apple-silicon",
    "apple_silicon",
    is_flag=True,
    default=None,
    help='Use this Mac\'s Apple Silicon GPU: tasks and apps that request flyte.Resources(gpu="AppleSilicon") run '
    "their work on it, natively on this Mac. Publishes onebox on this machine only. Kept by later starts.",
)
@click.option("--timeout", default=900, show_default=True, help="Seconds to wait for Union to be ready.")
@click.option("--recreate", is_flag=True, help="Replace the onebox container (its data volume stays).")
@click.option(
    "--organization",
    default=None,
    help=f"The organization for a new install: the one you signed up as, which your license key names. "
    f"Fixed once its data volume exists. Default for a new install: {ORG}.",
)
def start_onebox(
    image: str,
    with_addons: str | None,
    apple_silicon: bool | None,
    timeout: int,
    recreate: bool,
    organization: str | None = None,
) -> None:
    """Start Union on this machine, in one Docker container.

    Union in the image is under the Union License: https://www.union.ai/licensing/union-license
    """
    wanted = parse_addons(with_addons) if with_addons is not None else None
    _check_organization(organization)
    _ensure_docker()
    volume_org = _volume_organization()
    if organization and volume_org and organization != volume_org:
        raise click.ClickException(
            f"This install's data uses organization {volume_org}, which it keeps. To start over as {organization}, "
            "run `flyte stop onebox --delete --volume` (it deletes the data) and start again."
        )
    state = _state()
    if state is not None and not recreate:
        have = _container_addons()
        if wanted is not None and have is not None and wanted != have:
            raise click.ClickException(
                f"The onebox container has add-ons {', '.join(have) or 'none'}; "
                f"pass --recreate to switch to {', '.join(wanted) or 'none'} (your data stays)."
            )
        has_apple_silicon = bool(_container_apple_silicon())
        if apple_silicon and not has_apple_silicon:
            raise click.ClickException(
                "The onebox container was created without --apple-silicon; pass --recreate to add it (your data stays)."
            )
        if has_apple_silicon and state in ("paused", "running"):
            # The bridge does not outlive a reboot or `flyte stop onebox --delete`; resuming restarts it.
            _start_apple_silicon_bridge()
        if state == "paused":
            _docker("unpause", CONTAINER)
        if state in ("paused", "running"):
            if not _ready():
                _wait_ready(timeout)
            # The configs may be missing: deleted, or a container started by hand.
            _write_configs(volume_org or ORG)
            _print_ready(have)
            return
    if state is not None:
        if wanted is None:
            wanted = _container_addons()
        if apple_silicon is None:
            apple_silicon = bool(_container_apple_silicon())
        _docker("rm", "-f", CONTAINER)
    addons = wanted if wanted is not None else DEFAULT_ADDONS
    apple_silicon = bool(apple_silicon)
    apple_silicon_args: list[str] = []
    if apple_silicon:
        _start_apple_silicon_bridge()
        apple_silicon_args = _apple_silicon_env()
    # Apple Silicon workloads run their code on this Mac, so onebox is published on this machine only.
    bind = "127.0.0.1:" if apple_silicon else ""

    (CONFIG_DIR / "kube").mkdir(parents=True, exist_ok=True)
    if "/" in image.split(":", maxsplit=1)[0] and _docker("image", "inspect", image, check=False).returncode != 0:
        with console.status(f"Pulling {image}..."):
            _docker("pull", image)
    org = volume_org or organization or ORG
    if org != ORG and not _supports_organization(image):
        need = ".".join(str(n) for n in MIN_ORGANIZATION_VERSION)
        raise click.ClickException(
            f"Organization {org} needs a onebox image from Union {need} or later; {image} is "
            f"{_image_version(image) or 'older'}. Pass a newer --image, or run `flyte update onebox`."
        )
    if volume_org is None:
        _forget_uploads()
        _docker("volume", "create", "--label", f"{ORGANIZATION_LABEL}={org}", VOLUME)
    _docker(
        "run",
        "--detach",
        "--privileged",
        "--name",
        CONTAINER,
        "--label",
        f"{ADDONS_LABEL}={','.join(addons) or 'none'}",
        "--label",
        f"{APPLE_SILICON_LABEL}={'true' if apple_silicon else 'false'}",
        *_env("ADDONS", ",".join(addons) or "none"),
        *_env("ORGANIZATION", org),
        *apple_silicon_args,
        "--publish",
        f"{bind}{CONSOLE_PORT}:{CONSOLE_PORT}",
        "--publish",
        f"{bind}{S3_PORT}:{S3_PORT}",
        "--publish",
        f"{bind}{K8S_PORT}:6443",
        # Postgres and the bucket (local-path volumes) survive the container.
        "--volume",
        f"{VOLUME}:/var/lib/rancher/k3s/storage",
        "--volume",
        f"{(CONFIG_DIR / 'kube').resolve()}:/.kube",
        image,
    )
    _wait_ready(timeout)
    _write_configs(org)
    _print_ready(addons)


@click.command("onebox")
@click.option("--delete", is_flag=True, help="Remove the container instead of pausing it.")
@click.option("--volume", "delete_volume", is_flag=True, help="With --delete, also remove the data volume.")
def stop_onebox(delete: bool, delete_volume: bool) -> None:
    """Stop the Union started by `flyte start onebox`."""
    _ensure_docker()
    state = _state()
    if delete:
        if state is not None:
            _docker("rm", "-f", CONTAINER)
        if delete_volume:
            _docker("volume", "rm", VOLUME, check=False)
        if _stop_apple_silicon_bridge():
            console.print("[green]Apple Silicon bridge stopped.[/green]")
        console.print("[green]Union removed.[/green]" + ("" if delete_volume else " Its data volume stays."))
        return
    if state == "running":
        _docker("pause", CONTAINER)
        console.print("[green]Union paused.[/green] `flyte start onebox` resumes it.")
    else:
        console.print(f"[yellow]Union is not running ({state or 'no container'}).[/yellow]")


@click.command("onebox")
@click.option("--image", default=DEFAULT_IMAGE, show_default=True, help="The onebox image to update to.")
@click.option("--timeout", default=900, show_default=True, help="Seconds to wait for Union to be ready.")
@click.pass_context
def update_onebox(ctx: click.Context, image: str, timeout: int) -> None:
    """Update the Union started by `flyte start onebox` to the newest image.

    Pulls the image and, when it differs from the one the container runs, replaces the container. Its data
    volume, add-ons and --apple-silicon setting stay.
    """
    _ensure_docker()
    with console.status(f"Pulling {image}..."):
        _docker("pull", image)
    new = _docker("image", "inspect", "-f", "{{.Id}}", image).stdout.strip()
    version = _image_version(image) or image
    current = _container_image()
    if not current:
        console.print(f"Pulled {image} ({version}). `flyte start onebox` starts it.")
        return
    if current == new:
        console.print(f"[green]Union is up to date[/green] ({version}).")
        return
    console.print(f"Updating Union from {_image_version(current) or 'its current image'} to {version}.")
    ctx.invoke(start_onebox, image=image, with_addons=None, apple_silicon=None, timeout=timeout, recreate=True)
    # The image the container ran, now untagged (the pull moved its tag), is no longer used: free its space.
    tags = _docker("image", "inspect", "-f", "{{len .RepoTags}}", current, check=False)
    if tags.returncode == 0 and tags.stdout.strip() == "0":
        _docker("image", "rm", current, check=False)


# `flyte start|stop|update selfhosted-base` run the onebox commands too.
start_selfhosted_base = copy.copy(start_onebox)
start_selfhosted_base.name = "selfhosted-base"
stop_selfhosted_base = copy.copy(stop_onebox)
stop_selfhosted_base.name = "selfhosted-base"
update_selfhosted_base = copy.copy(update_onebox)
update_selfhosted_base.name = "selfhosted-base"
