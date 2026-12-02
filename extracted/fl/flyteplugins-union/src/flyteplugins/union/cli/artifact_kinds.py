"""``flyte get volumes`` and ``flyte get snapshots``: artifacts by what they are.

A volume committed with an artifact name is registered with the artifact
service as kind ``volume``, and so is the disk a sandbox session publishes;
a disk that also holds its session's memory (a suspend, ``sb.snapshot()``)
is kind ``snapshot``. Each command lists the artifacts of its kind, newest
first; with NAME, the versions of that one.

The kind is the artifact's reserved ``flyte.io/kind`` attr, which the
artifact service filters on. Volumes and sandbox disks published before
they had a kind of their own are kind ``data`` and are not listed here.

flyte and the remote objects are imported inside the commands, so loading the
entry point stays cheap.
"""

from __future__ import annotations

from typing import Any, List, Optional, Tuple

import rich_click as click
from flyte.cli import _common as common


def _size(n: Optional[str]) -> str:
    """``n`` bytes as a person reads them; ``-`` when the artifact doesn't say."""
    try:
        size = float(n)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "-"
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if size < 1024 or unit == "TiB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return "-"


def _common_row(a: Any) -> List[Tuple[str, Any]]:
    return [
        ("name", a.name),
        ("version", a.version),
    ]


def _created(a: Any) -> List[Tuple[str, Any]]:
    return [
        ("created_at", a.pb2.created_at.ToDatetime().isoformat(timespec="seconds")),
        ("created_by", a.created_by or "-"),
    ]


def volume_row(a: Any) -> List[Tuple[str, Any]]:
    """One volume artifact: where it is and how big, and the sandbox run that
    published it if one did."""
    md = a.pb2.spec.info.user_metadata
    return [
        *_common_row(a),
        ("volume", md.get("volume/name") or "-"),
        ("size", _size(md.get("volume/used_bytes"))),
        ("sandbox_run", md.get("sandbox/run") or "-"),
        ("locator", md.get("volume/locator") or "-"),
        *_created(a),
    ]


def snapshot_row(a: Any) -> List[Tuple[str, Any]]:
    """One snapshot: the sandbox run it is of, and the VM a restore of its
    memory needs."""
    md = a.pb2.spec.info.user_metadata
    return [
        *_common_row(a),
        ("sandbox_run", md.get("sandbox/run") or "-"),
        ("runtime", md.get("sandbox/runtime_class") or "-"),
        ("vcpus", md.get("sandbox/vcpus") or "-"),
        ("mem_mib", md.get("sandbox/mem_mib") or "-"),
        ("base", md.get("sandbox/base") or "-"),
        *_created(a),
    ]


def _list(
    cfg: common.CLIConfig,
    kind: str,
    title: str,
    row,
    name: Optional[str],
    limit: int,
    project: Optional[str],
    domain: Optional[str],
) -> None:
    from flyte.artifacts import KIND_KEY
    from flyte.remote import Artifact

    cfg.init(project=project, domain=domain)
    console = common.get_console()
    try:
        # attrs= rather than kind=: flyte's Kind literal names its own three kinds only.
        found = list(Artifact.listall(name, limit=limit, project=project, domain=domain, attrs={KIND_KEY: kind}))
    except Exception as e:
        raise click.ClickException(f"Unable to list {title.lower()}: {e}") from e
    if not found:
        console.print(f"[yellow]No {title.lower()} found.[/yellow]")
        return
    console.print(common.format(f"{title} of {name}" if name else title, [row(a) for a in found], cfg.output_format))


@click.command("volumes", cls=common.CommandBase)
@click.argument("name", type=str, required=False)
@click.option("--limit", type=int, default=100, show_default=True, help="Most volumes to list.")
@click.pass_obj
def get_volumes(
    cfg: common.CLIConfig,
    name: Optional[str],
    limit: int,
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """List the volumes registered as artifacts, newest first.

    A volume committed with an artifact name is one, and so is the disk a
    sandbox session publishes. With NAME, lists the versions of that artifact.

    Examples:

        $ flyte get volumes

        $ flyte get volumes training-corpus

        $ flyte -of json get volumes --limit 20
    """
    from flyteplugins.union.io._base_volume import VOLUME_ARTIFACT_KIND

    _list(cfg, VOLUME_ARTIFACT_KIND, "Volumes", volume_row, name, limit, project, domain)


@click.command("snapshots", cls=common.CommandBase)
@click.argument("name", type=str, required=False)
@click.option("--limit", type=int, default=100, show_default=True, help="Most snapshots to list.")
@click.pass_obj
def get_snapshots(
    cfg: common.CLIConfig,
    name: Optional[str],
    limit: int,
    project: Optional[str] = None,
    domain: Optional[str] = None,
):
    """List the snapshots of sandboxes, newest first.

    A snapshot is a sandbox's disk together with its session's memory: what a
    suspended sandbox, or ``sb.snapshot()``, publishes. With NAME (the
    sandbox's name, which its snapshots are published under), lists the
    versions of that one.

    Examples:

        $ flyte get snapshots

        $ flyte get snapshots my-agent

        $ flyte -of json get snapshots --limit 20
    """
    from flyteplugins.union.io._base_volume import SNAPSHOT_ARTIFACT_KIND

    _list(cfg, SNAPSHOT_ARTIFACT_KIND, "Snapshots", snapshot_row, name, limit, project, domain)
