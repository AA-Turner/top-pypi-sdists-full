"""`flyte explore volume` CLI command.

MVP surface (PRD: *Implementation Phases 4*):

* ``flyte explore volume RUN_NAME [ACTION_NAME] [--op-name NAME]`` — resolve
  a Volume value off a prior run's action, download its metadata index, and
  open an interactive TUI over the directory tree. ``ACTION_NAME`` defaults
  to the root action ``a0``; with no ``--op-name`` the action's outputs are
  searched for a Volume, then its inputs.
* ``flyte explore volume --from-file PATH --store-type T`` — developer
  escape hatch for inspecting an already-downloaded index file without
  involving the Flyte control plane.

In either form: no FUSE, no content download — only the (small) metadata
index is read. Lineage is walked to its root by following each version's
``parent_produced_by.locator`` to the next published metadata object, so
the explore TUI can step through the full history and jump to the action
that produced any version.
"""

from __future__ import annotations

import asyncio
import shutil
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Optional

import rich_click as click

from flyteplugins.union.cli import _output as output
from flyteplugins.union.cli._object_store import ensure_access, friendly_errors, volume_uri
from flyteplugins.union.cli._volume_index import MissingDependencyError, open_index
from flyteplugins.union.cli._volume_ref import VolumeRef, volume_ref_options
from flyteplugins.union.io._internal._juicefs._metadata import (
    BADGER,
    METADATA_STORE_TYPES,
    get_metadata_store,
    unsupported_store_message,
)

if TYPE_CHECKING:
    from flyteplugins.union.remote import VolumeExplore


@click.group("explore")
def explore() -> None:
    """Explore artifacts produced by Flyte runs."""


@explore.command("volume")
@click.argument("run_name", required=False, metavar="RUN")
@click.argument("action_name", required=False, metavar="[ACTION]")
@click.option(
    "--op-name",
    "op_name",
    type=str,
    default=None,
    help="Name of the Volume value on the action (output or input). "
    "If omitted, the action's outputs are searched for a Volume, then its inputs.",
)
@click.option(
    "--from-file",
    "from_file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help="Skip remote resolution; open a local Volume .json or raw index file directly.",
)
@click.option(
    "--store-type",
    type=click.Choice(METADATA_STORE_TYPES),
    default=BADGER,
    show_default=True,
    help="Backend type when --from-file points at a raw index. Read from the Volume value otherwise.",
)
@click.option(
    "--name",
    type=str,
    default=None,
    help="Display name shown in the TUI header (only meaningful with --from-file on a raw index).",
)
@volume_ref_options
@click.pass_obj
def explore_volume(
    cfg,
    run_name: Optional[str],
    action_name: Optional[str],
    op_name: Optional[str],
    from_file: Optional[Path],
    store_type: str,
    name: Optional[str],
    project: Optional[str],
    domain: Optional[str],
    region: Optional[str],
) -> None:
    """Browse a Volume's metadata index in an interactive TUI.

    RUN may also be a volume locator (s3://..., gs://...), which needs no
    control plane. Otherwise ACTION defaults to the root action ``a0``, and
    when ``--op-name`` is omitted the action's outputs are searched for a
    Volume, then its inputs.

    Examples:

        # Root action's Volume, auto-discovered.
        $ flyte explore volume my-run

        # A specific action; still auto-discovers the Volume op.
        $ flyte explore volume my-run my-action

        # Pin the exact output (or input) to explore.
        $ flyte explore volume my-run my-action --op-name ckpt

        # A published version by its locator, with no control plane involved.
        $ flyte explore volume s3://bucket/versions/ab/metadata.json

        # Different project / domain than the CLI default.
        $ flyte explore volume my-run my-action --project p --domain d

        # Already-downloaded Volume .json — no control-plane round-trip.
        $ flyte explore volume --from-file ./my-volume.json

        # Raw index file — debug path.
        $ flyte explore volume --from-file ./index.bak
    """
    from flyteplugins.union.remote import VolumeExplore, VolumeResolveError

    try:
        if from_file is not None:
            # ``.json`` is a Volume value; anything else is a raw index.
            if from_file.suffix == ".json":
                ve = VolumeExplore.from_volume_json(from_file)
                asyncio.run(_open_explore(ve, title=f"Volume: {ve.volume.name}", subtitle=_summary_subtitle(ve.volume)))
            else:
                _run_with_raw_index(from_file, store_type=store_type, display_name=name or from_file.name)
            return
        if not run_name:
            raise click.UsageError("Pass RUN [ACTION] [--op-name NAME], a locator, or --from-file PATH.")

        volume_ref = VolumeRef.from_args(run_name, action_name, op_name)
        volume_ref.connect(cfg, project=project, domain=domain)
        asyncio.run(_explore_ref(volume_ref, region=region))
    except (MissingDependencyError, VolumeResolveError) as e:
        # Render the (multi-line) install instructions / resolution errors
        # cleanly rather than squashing them into Click's exception template.
        raise click.ClickException(str(e)) from e


# --- explore orchestration (thin layer over remote.VolumeExplore) -----------


async def _explore_ref(volume_ref: VolumeRef, *, region: Optional[str]) -> None:
    """Resolve ``volume_ref`` the way ``flyte mount volume`` does, then open it."""
    with output.status(f"[bold]Resolving[/] {volume_ref}\u2026"):
        ve = await volume_ref.resolve(region=region)
    if volume_ref.locator:
        subtitle = _summary_subtitle(ve.volume)
    else:
        subtitle = _handle_subtitle(volume_ref.run_name, volume_ref.action_name, ve.op_label or "?", ve.volume)
    await _open_explore(ve, title=f"Volume: {ve.volume.name}", subtitle=subtitle)


def _run_with_raw_index(index_path: Path, *, store_type: str, display_name: str) -> None:
    from flyteplugins.union.cli._volume_session import ExploreSession

    async def _go() -> None:
        async with open_index(index_path=str(index_path), store_type=store_type) as reader:
            summary = await reader.summary()
            session = ExploreSession.for_reader(reader, summary, name=display_name)
            try:
                await _launch_tui(session=session, title=f"Volume: {display_name}", subtitle=f"backend: {store_type}")
            finally:
                await session.aclose()

    asyncio.run(_go())


async def _open_explore(ve: VolumeExplore, *, title: str, subtitle: str) -> None:
    """Download ``ve``'s index and launch the explore TUI over its lineage.

    The TUI runs exactly once: lineage discovery and parent-index downloads all
    happen *inside* the app (left pane), so navigating versions never tears the
    screen down. The session opened here owns every ancestor reader; version
    0's reader is owned by the ``open_index`` context below.
    """
    from flyteplugins.union.cli._volume_session import ExploreSession

    vol = ve.volume
    if vol.index is None:
        raise click.ClickException(f"Volume {vol.name!r} has no published index \u2014 nothing to explore.")
    try:
        store = get_metadata_store(vol.metadata_store_type)
    except ValueError as e:
        raise click.ClickException(unsupported_store_message(vol.metadata_store_type, vol.name)) from e

    # A --from-file Volume did not come through VolumeRef.resolve, so prepare
    # access here too; for one that did, this is already done and costs nothing.
    uri = volume_uri(vol)
    ensure_access(uri)

    work_dir = Path(tempfile.mkdtemp(prefix="vol-explore-dl-"))
    try:
        local_index = work_dir / ("current-" + store.published_filename())
        # The index download (and the juicefs dump inside ``open_index``) is
        # the slow part, so spin rather than stall.
        with output.status(f"[bold]Downloading[/] index for {vol.name}\u2026"), friendly_errors(uri):
            await ve.download_index(str(local_index))

        async with open_index(index_path=str(local_index), store_type=store.name) as reader:
            summary = await reader.summary()
            session = ExploreSession.for_volume(ve, reader=reader, summary=summary)
            try:
                await _launch_tui(session=session, title=title, subtitle=subtitle)
            finally:
                await session.aclose()
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


def _summary_subtitle(vol) -> str:
    bits = []
    if vol.bucket:
        bits.append(f"bucket: {vol.bucket}")
    if vol.metadata_store_type:
        bits.append(f"backend: {vol.metadata_store_type}")
    if vol.used_bytes is not None:
        bits.append(f"size: {vol.used_bytes:,} bytes")
    if vol.inode_count is not None:
        bits.append(f"inodes: {vol.inode_count:,}")
    return "  \u00b7  ".join(bits)


def _handle_subtitle(run_name: str, action_name: str, op_name: str, vol) -> str:
    bits = [f"run: {run_name}", f"action: {action_name}", f"op: {op_name}"]
    if vol.metadata_store_type:
        bits.append(f"backend: {vol.metadata_store_type}")
    return "  \u00b7  ".join(bits)


async def _launch_tui(*, session, title: str, subtitle: str) -> None:
    # Lazy import so missing-textual surfaces as a friendly ImportError
    # from inside the launcher rather than at module import time.
    from flyteplugins.union.cli._tui import launch_volume_explore

    await launch_volume_explore(session=session, title=title, subtitle=subtitle)
