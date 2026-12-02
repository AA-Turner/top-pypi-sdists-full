"""``flyte mount volume`` — mount a Union Volume on this machine, without FUSE.

Serves the volume over NFSv3 on loopback and lets the operating system's own
NFS client mount it. That is what makes macOS possible: mounting the usual way
needs macFUSE, a kernel extension whose load requires an interactive approval,
so it cannot be installed unattended and cannot be exercised in CI at all.
``mount_nfs`` against 127.0.0.1 needs neither root nor a kext.

On Linux the kernel mount still needs CAP_SYS_ADMIN however the filesystem is
served, so this buys nothing over ``juicefs mount`` there, and nothing at all
inside an unprivileged task pod — those keep using the broker's FUSE descriptor
handoff. ``--transport nfs`` on Linux exists for comparing the two.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import platform
import signal
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple, Optional

import rich_click as click

if TYPE_CHECKING:
    from flyteplugins.union.io._working_copy import StorageIdentity

from flyteplugins.union.cli import _output as output
from flyteplugins.union.cli._object_store import (
    align_region,
    describe,
    ensure_access,
    friendly_errors,
    resolve_aws_profile,
    volume_uri,
)
from flyteplugins.union.cli._volume_ref import VolumeRef, volume_ref_options

_FORK_SUFFIX_ENV = "UNION_VOLUME_LOCAL_FORK_SUFFIX"


@click.group("mount")
def mount() -> None:
    """Mount Union resources on this machine."""


def _default_fork_name(base: str) -> str:
    """Name a local fork after the host, so two laptops' forks stay apart."""
    suffix = os.environ.get(_FORK_SUFFIX_ENV) or platform.node().split(".")[0] or "local"
    return f"{base}-{suffix}-{time.strftime('%Y%m%d-%H%M%S')}"


def _writable(vol):
    """``vol`` as its writable class, for writing to a published version in place (``--no-fork``)."""
    from flyteplugins.union.io._base_volume import _coerce_class
    from flyteplugins.union.io._rw_volume import _rw_class_for

    # Already sealable: hand it back untouched. Tested by capability rather
    # than class because coercing rebuilds the model and drops the private
    # state recording where a handle is MOUNTED -- so it must run before
    # mount(), never between mount and seal.
    if hasattr(vol, "finalize"):
        return vol

    return _coerce_class(vol, _rw_class_for(vol))


def _refuse_block_on_macos(vol) -> None:
    """A block volume cannot be mounted on macOS; say so instead of failing later.

    Block mode stores one sparse ext4 image inside the volume and attaches it
    with losetup. macOS has neither loop devices nor an ext4 driver, so there is
    nothing to attach it to. Mounting the volume over NFS *would* work and would
    show exactly one opaque multi-gigabyte image file — which is not what
    anyone asking for this wants. The class docstring already notes a block
    volume is not browsable file by file even on Linux.
    """
    if not getattr(vol, "block_size", None) or sys.platform != "darwin":
        return
    raise click.ClickException(
        f"{vol.name!r} is a block volume (one ext4 image, size {vol.block_size}) and cannot be "
        "mounted on macOS: there is no ext4 driver and no loop device to attach the image to.\n\n"
        "Over NFS you would see the image file, not its contents.\n"
        "Mount it on Linux, where block mode works, or copy out what you need from a task."
    )


# What ends a local mount: Ctrl-C, `kill`, and the terminal closing. SIGHUP
# matters most: without a handler, closing the terminal kills Python with no
# teardown, and the client, in its own session, keeps serving the mount.
_STOP_SIGNALS = tuple(getattr(signal, name) for name in ("SIGINT", "SIGTERM", "SIGHUP") if hasattr(signal, name))


@contextlib.contextmanager
def _on_stop_signal(handler):
    """Route the stop signals to ``handler`` on the running loop, then restore them.

    loop.add_signal_handler, not signal.signal from a thread: the latter only
    works on the main thread, and an earlier version raised ValueError the
    instant the mount came up, so the volume was committed and unmounted 0.07 s
    after it was mounted.
    """
    loop = asyncio.get_running_loop()
    installed = []
    for sig in _STOP_SIGNALS:
        try:
            loop.add_signal_handler(sig, handler)
            installed.append(sig)
        except (NotImplementedError, RuntimeError, ValueError):
            # Windows has no add_signal_handler; Ctrl-C still arrives there as
            # KeyboardInterrupt, which the caller treats the same way.
            pass
    try:
        yield
    finally:
        for sig in installed:
            with contextlib.suppress(Exception):
                loop.remove_signal_handler(sig)


def _client_pid(vol, mount_path: str) -> Optional[int]:
    proc = type(vol)._live_procs.get(mount_path)
    return proc.pid if proc is not None else None


def _cleanup_steps(mount_path: str, pid: Optional[int]) -> str:
    """How to take a mount down by hand when this command could not."""
    from flyteplugins.union.io._base_volume import force_unmount_commands

    steps = [f"kill {pid}"] if pid else []
    steps.append(" ".join(force_unmount_commands(mount_path)[-1]))
    return "\n".join(f"  {step}" for step in steps)


def _mounted_panel(vol, path: Path, *, writable: bool, commit: bool, log_path: str) -> None:
    from rich.markup import escape

    if not writable:
        on_exit = "unmount"
    elif commit:
        on_exit = "unmount and publish your changes as a new version"
    else:
        on_exit = "unmount and discard your changes"
    pid = _client_pid(vol, str(path))
    output.panel(
        "Mounted",
        f"[green bold]{escape(str(path))}[/]  [dim]({'read-write' if writable else 'read-only'})[/]\n\n"
        f"Press Ctrl-C here to {on_exit}. Keep this terminal open while you use the mount.\n\n"
        f"[dim]Client log:  {escape(log_path)}\n"
        f"If this terminal is killed, clean up with:\n{escape(_cleanup_steps(str(path), pid))}[/]",
    )


async def _mount_and_hold(
    vol,
    *,
    mountpoint: Path,
    commit: bool,
    transport: str,
    warmup: tuple = (),
    working_copy_family: Optional[str] = None,
    **mount_kw,
) -> None:
    """Mount, hand the terminal over until a stop signal, then publish or let go.

    Teardown is owned by one ``finally``, which also runs when the mount is
    interrupted while still coming up. Publishing is the one step allowed to
    fail: if it does, the mount is still taken down, and the error says what
    was not published.
    """
    from flyteplugins.union.io._ro_volume import ROVolume

    # Writable follows the class: an ROVolume is read-only by construction, and
    # its mount() takes no read_only flag.
    writable = not isinstance(vol, ROVolume)
    if writable:
        mount_kw["read_only"] = False
    log_path = vol._default_log_path()
    mounted: Optional[Path] = None
    stop = asyncio.Event()
    try:
        # Installed BEFORE the mount, not after it. A SIGTERM arriving while
        # the mount or the warmup was still running used to keep its default
        # disposition and kill the process outright, so the `finally` below
        # never ran: the JuiceFS client could be left mounted and its metadata
        # engine live with no owner. (The local work survived either way -- the
        # flock dies with the process and `meta/` is only ever complete or
        # absent -- but "stopping unmounts and publishes" has to be true even
        # during startup.)
        #
        # It only sets the event; it does not cancel a half-built mount, which
        # would leave the hardest state of all to reason about. Startup runs to
        # completion or error, and teardown follows immediately.
        with _on_stop_signal(stop.set):
            with output.status(f"[bold]Mounting[/] {vol.name!r} ({transport})\u2026"):
                mounted = await vol.mount(
                    mount_path=str(mountpoint), transport=transport, log_path=log_path, **mount_kw
                )
            if warmup and not stop.is_set():
                await _warm_cache(vol, mounted, warmup)
            if not stop.is_set():
                _mounted_panel(vol, mounted, writable=writable, commit=commit, log_path=log_path)
                await stop.wait()
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass  # A stop request that arrived as an exception; same intent.
    finally:
        await _teardown(
            vol,
            mountpoint=mountpoint,
            mounted=mounted,
            writable=writable,
            commit=commit,
            working_copy_family=working_copy_family,
        )


async def _published_object_is_readable(locator: Optional[str]) -> bool:
    """Whether the metadata object a seal just named actually exists.

    Called before deleting a working copy, and only for that. The seal's return
    value is not enough on its own: the metadata write is best-effort inside the
    library, so ``finalize()`` can hand back a perfectly good-looking locator
    for an object whose PUT got a 503 and was logged and swallowed. A task
    survives that -- the value is still in its outputs -- but a CLI user has
    nothing except this locator, and the local store is about to go.

    A failure to *check* counts as "not readable", so the copy is kept. Keeping
    a copy that turns out to be redundant costs disk; deleting one that turns
    out to be the only copy costs the work.
    """
    if not locator:
        return False
    try:
        import flyte.storage as storage

        return bool(await storage.exists(locator))
    except Exception:
        logging.getLogger(__name__).warning(
            "[mount] could not confirm the published object at %s", locator, exc_info=True
        )
        return False


async def _teardown(
    vol,
    *,
    mountpoint: Path,
    mounted: Optional[Path],
    writable: bool,
    commit: bool,
    working_copy_family: Optional[str] = None,
) -> None:
    """Publish (when asked) and unmount; never leave the mount behind silently."""
    mount_path = str(mounted or mountpoint)
    pid = _client_pid(vol, mount_path)

    def still_working() -> None:
        output.console().print(
            "[yellow]Still unmounting; please wait.[/] If it is stuck, clean up from another terminal with:\n"
            + _cleanup_steps(mount_path, pid)
        )

    publish_error: Optional[Exception] = None
    # A second Ctrl-C (or the terminal closing) must not cut a publish in half.
    with _on_stop_signal(still_working):
        if mounted is not None and writable and commit:
            try:
                with output.status("[bold]Unmounting[/] and publishing\u2026"):
                    ro = await vol.finalize(publish_artifact=False)
                published = getattr(ro, "locator", None)
                if not published:
                    # finalize() returned without raising, but named no
                    # version. That is not evidence of a publish, and it is
                    # certainly not grounds for deleting the only copy of the
                    # data -- so treat it as a failed publish, which keeps the
                    # store and reports it, rather than as a success.
                    raise RuntimeError("finalize() returned without naming a published version")
                if working_copy_family is not None:
                    from flyteplugins.union.io import _working_copy as wc

                    # A truthy locator is NOT proof that the version is
                    # readable. `_publish_metadata` is best-effort by design:
                    # it logs and swallows a failed write, which is right for a
                    # task, where the Volume value still rides on the wire and
                    # only discoverability as an ancestor is lost. It is wrong
                    # here, because that locator is the user's only handle and
                    # the next thing we would do is delete the only other copy
                    # of the data. So confirm the object before trusting it.
                    if await _published_object_is_readable(published):
                        # retire(), not drop_meta(): the descriptor has to go
                        # too. Leaving it behind means the next mount rebuilds
                        # the fork as it was BEFORE this seal and shows none of
                        # what was just published. The chunk cache is a sibling
                        # and survives, so the slow thing to re-fetch is kept.
                        wc.retire(working_copy_family)
                    else:
                        output.console().print(
                            f"[yellow]Published, but could not confirm[/] that {published} is readable, "
                            "so the local work was KEPT.\n"
                            f"[dim]Check the version, then drop the local copy with: "
                            f"flyte forget volume {working_copy_family} --discard[/]"
                        )
                output.locator_panel("Committed", published, str(mountpoint))
                return
            except Exception as e:
                publish_error = e
        try:
            with output.status("[bold]Unmounting[/]\u2026"):
                await vol.abandon()
        except Exception as e:
            raise click.ClickException(
                f"Could not unmount {mount_path}: {e}\n\nClean up by hand:\n{_cleanup_steps(mount_path, pid)}"
            ) from e

    if publish_error is not None:
        kept = ""
        if working_copy_family is not None:
            # The single most important sentence in this error: the work is not
            # gone. Someone who reads "nothing was published" and nothing else
            # may reasonably conclude it is, and then clean up.
            # "Re-run the same command", not a reconstructed one. A resume
            # keys on the volume's FAMILY, which all three naming forms
            # resolve to -- so the command that got here works again, whereas
            # the obvious-looking `--artifact <family>` is a dead end: the
            # family is the chunk prefix, and a volume named by --locator or
            # --run has no artifact of that name to resolve.
            kept = (
                "\n\nYour work is still on this machine, and running the same mount command "
                "again resumes it.\n"
                f"  flyte status volume {working_copy_family}   # confirm it is still here"
            )
        raise click.ClickException(
            f"Could not publish {vol.name!r}: {describe(publish_error) or publish_error}\n\n"
            "The mount was taken down and nothing was published." + kept
        ) from publish_error
    if mounted is not None and writable and not commit:
        if working_copy_family is not None:
            from flyteplugins.union.io import _working_copy as wc

            # --no-commit means "do not publish", NOT "destroy". The store is
            # still here and the next mount resumes it; saying "discarded"
            # would be a lie that costs someone their work when they believe
            # it and run forget.
            output.console().print(
                f"[yellow]Not published.[/] The work is still on this machine and the next mount resumes it.\n"
                f"[dim]Throw it away with: flyte forget volume {working_copy_family} --discard[/]"
            )
        else:
            output.console().print("[yellow]Discarded:[/] nothing was published.")


# --------------------------------------------------------------------------
# The local working copy
# --------------------------------------------------------------------------


def _storage_of(vol) -> "StorageIdentity":
    """The storage identity to record for, or compare against, a volume."""
    from flyteplugins.union.io import _working_copy

    bucket = vol.bucket or ""
    scheme, _, _rest = bucket.partition("://")
    return _working_copy.StorageIdentity(
        scheme=(vol.storage or scheme or "s3"),
        # The WHOLE URI. Keeping only the host made two volumes under
        # different prefixes of one bucket compare equal.
        bucket=bucket,
        metadata_prefix=getattr(vol, "metadata_prefix", None),
        endpoint=vol.endpoint,
        region=vol.region,
        format_name=vol.family,
    )


def _is_interactive() -> bool:
    """Whether there is a human at the other end to answer a prompt.

    Its own function so it can be replaced in a test. Reading
    ``sys.stdin.isatty()`` inline is untestable through click's CliRunner,
    which swaps ``sys.stdin`` when it invokes the command -- so a patch applied
    beforehand lands on an object the command never sees, and the test silently
    exercises the non-interactive branch while claiming to test the prompt.
    """
    try:
        return sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def _ask_keep_local(copy, *, newer: str) -> bool:
    """Ask whether to keep unsealed local work when the remote has moved on.

    Returns True to keep it. Keeping is the default everywhere, including when
    there is nothing to ask -- a pipe, a CI job, a mount run from a script --
    because keeping is the choice that cannot lose anything. A prompt that
    times out, or that nobody is there to read, must never be read as consent
    to delete.
    """
    console = output.console()
    console.print(
        f"\n[yellow]{copy.handle!r} has moved on since you forked it.[/]\n"
        f"  your local work:  [bold]{copy.fork_name}[/] [dim](forked from {copy.base_locator})[/]\n"
        f"  now published:    [dim]{newer}[/]\n"
    )
    if not _is_interactive():
        console.print(
            "[dim]Not a terminal, so keeping your local work. Pass --discard-local to "
            "throw it away and start from the published version.[/]"
        )
        return True
    return not click.confirm(
        "Discard your local work and start from the newly published version?",
        default=False,
    )


class _Resumed(RuntimeError):
    """Raised to report a resume that cannot safely proceed."""


async def _open_working_copy(resolved, *, fork_name: Optional[str], detach_artifact: bool, discard_local: bool):
    """Return the volume to mount, creating or resuming a working copy.

    Runs with the working copy's lock already held by the caller, which is what
    makes the decision here safe to act on: nothing can start a mount, write,
    and exit between the moment this chooses a fork and the moment that fork is
    mounted. The first implementation decided first and locked afterwards, and
    two well-behaved processes could still destroy each other's work.
    """
    from flyteplugins.union.io import _working_copy as wc
    from flyteplugins.union.io._ro_volume import ROVolume

    family = resolved.family
    copy = wc.load(family)
    wanted = _storage_of(resolved)

    if copy is not None and not wanted.matches(copy.storage):
        # Same family name, different storage. Mounting the recorded fork would
        # serve bytes from somewhere the user did not ask for; restoring over it
        # would destroy work. So neither: refuse and name both.
        # Reports the differing FIELDS, not describe(): two namespaces that
        # differ only in a metadata prefix under the same bucket describe
        # identically, and "belongs to X, but you asked for X" is a dead end.
        raise _Resumed(
            f"the working copy for {family!r} belongs to different storage than you asked for.\n"
            f"  {copy.storage.explain_difference(wanted)}\n"
            f"(recorded first, then requested)\n\n"
            f"Seal it or throw it away before mounting the other one:\n"
            f"  flyte mount volume <dir> {copy.naming_flags}   # then Ctrl-C to publish\n"
            f"  flyte forget volume {copy.handle} --discard         # or lose it"
        )

    if copy is None and wc.descriptor_state(family) == "unreadable":
        # A descriptor is THERE; this client just cannot read it. That is not
        # the same as no descriptor, and treating it as one deleted the store
        # and then failed to replace the file -- work gone, family still
        # unusable. Both go together or neither does.
        if not discard_local:
            raise _Resumed(
                str(wc.UnreadableDescriptor(family, wc.descriptor_path(family), has_work=wc.has_unsealed_work(family)))
                + "\n\nUpgrade this client to read it, or throw the whole local copy away:\n"
                + f"  flyte forget volume {family} --discard"
            )
        wc.abandon_unreadable(family)
        output.console().print(f"[yellow]Discarded[/] an unreadable local copy of {family!r} (descriptor and store).")

    if copy is None and discard_local and wc.discard_orphan_store(family):
        output.console().print(f"[yellow]Discarded[/] an orphaned metadata store for {family!r}.")

    if copy is not None and discard_local:
        had_work = wc.has_unsealed_work(family)
        # reset(), not forget(): we are already holding this copy's lock, and
        # forget() would try to take it again and fail as busy -- leaving the
        # descriptor in place so the create below is refused as a duplicate.
        wc.reset(family)
        if had_work:
            output.console().print(f"[yellow]Discarded[/] the unsealed local work for {family!r}.")
        copy = None

    if copy is not None:
        unsealed = wc.has_unsealed_work(family)
        if unsealed and resolved.locator and resolved.locator != copy.base_locator:
            # The published version this copy was forked from is no longer the
            # one the name resolves to: somebody sealed a newer version while
            # this work sat here. Both choices are legitimate, and only one of
            # them is destructive, so the destructive one is never the default
            # and never implicit.
            if not _ask_keep_local(copy, newer=resolved.locator):
                wc.reset(family)
                output.console().print(f"[yellow]Discarded[/] the unsealed local work for {family!r}.")
                copy = None

    if copy is not None:
        # The caller holds `copy.lock`, so no other CLI is here. That is not
        # the same as "the store is free": `copy.lock` dies with the CLI
        # process, while the juicefs CLIENT is a child that a SIGKILL on the
        # CLI does not take with it. It survives, keeps serving the old mount,
        # and keeps Badger's directory lock -- so a resume after exactly the
        # kill this feature exists for walked past this check and died inside
        # `juicefs config` with a FATAL and a traceback. Two locks, two
        # lifetimes; ask the one that gates the store.
        if wc.store_lock_state(family) == "held":
            from flyteplugins.union.io._base_volume import force_unmount_commands

            # The client's pid, which is NOT the dead CLI's: badger records
            # it in the store's own lock file. The stale owner record is where
            # the old mount was -- written while its CLI lived and left behind
            # when it died, which makes it the only trace of that path.
            holder = wc.store_lock_holder(family)
            stale = wc.read_owner(family)
            steps = [f"kill {holder}"] if holder else ["# find it with: pgrep -f 'juicefs mount'"]
            # The recorded pid can be stale even while the lock is held (a
            # crash between flock and the write), so the command is offered,
            # never run.
            if stale is not None and stale.mount_path:
                steps.append(" ".join(force_unmount_commands(stale.mount_path)[-1]))
            raise _Resumed(
                f"the local index for {family!r} is still locked by a juicefs client"
                + (f" (pid {holder})" if holder else "")
                + ".\n"
                "Its CLI is gone, but the client it started outlived it and is still serving the "
                "earlier mount"
                + (f" at {stale.mount_path}" if stale is not None and stale.mount_path else "")
                + ".\n\n"
                # NOT "flyte unmount volume": that asks the CLI to stop, and
                # publishing is the CLI's job. There is no CLI here, and the
                # orphaned client cannot publish by itself. Killing it is the
                # way forward, and it is safe because the work is in the index
                # on disk, not inside that process.
                #
                # No rich markup either -- this becomes a ClickException,
                # whose message prints literally. See test_cli_error_messages.
                "Your unpublished work is safe: it is in the local index, not in that process. "
                "Stop the client, then mount again -- the resume picks the work up, and Ctrl-C "
                "publishes it.\n\n" + "\n".join(f"  {s}" for s in steps)
            )
        unsealed = wc.has_unsealed_work(family)
        vol = _writable(ROVolume.model_validate_json(copy.volume_json))
        if unsealed:
            # Resume: the store on disk is the authority, and no network is
            # needed to get here -- the fork's record came out of the
            # descriptor rather than out of the bucket.
            staged = wc.staged_bytes(family)
            extra = f", {wc.human_bytes(staged)} not yet uploaded" if staged else ""
            output.console().print(
                f"[green]Resuming[/] [bold]{copy.fork_name}[/] [dim](unsealed work on disk{extra})[/]"
            )
        else:
            output.console().print(f"[green]Reusing[/] [bold]{copy.fork_name}[/] [dim](nothing unsealed)[/]")
        return vol, copy, True

    if wc.has_orphaned_store(family):
        # A store nothing names. Mounting would adopt it as this fork's index,
        # because "keep" takes whatever is there -- so refuse rather than
        # either serving it or deleting it. --discard-local is the way through.
        raise _Resumed(str(wc.OrphanedStore(family, wc.meta_dir(family))))

    name = fork_name or _default_fork_name(resolved.name)
    with output.status(f"[bold]Forking[/] to {name!r}\u2026"):
        # Inherit the artifact identity by default: sealing publishes no
        # artifact VERSION either way, so it costs nothing and gives the branch
        # a lineage edge back to where it came from. Without it a local fork is
        # an orphan no name can find again.
        vol = await resolved.fork(name, artifact=None if detach_artifact else ...)
    output.console().print(f"[green]Forked[/] to [bold]{name}[/] [dim](no data copied)[/]")

    copy = wc.WorkingCopy(
        family=family,
        # What was actually created, not what we asked for.
        fork_name=vol.name or name,
        base_locator=resolved.locator or "",
        fork_locator=vol.locator or "",
        artifact=None if detach_artifact else (resolved.artifact or resolved.last_published_artifact_name),
        artifact_version=None if detach_artifact else resolved.last_published_artifact_version,
        # The identity of what the USER ASKED FOR, not of the fork we made.
        #
        # Every later mount compares against the resolved volume, so recording
        # the fork made the check asymmetric: a fork that did not carry
        # `metadata_prefix` or `region` forward produced a namespace that could
        # never match the base again, and every second mount was refused as
        # "belongs to different storage" -- with the suggested remedy being
        # `forget --discard`, i.e. throw the work away. A false refusal here is
        # far more dangerous than it looks, so the two sides are made identical
        # by construction instead of by hoping fork() copies every field.
        storage=_storage_of(resolved),
        volume_json=vol.model_dump_json(),
        created_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    )
    try:
        wc.create(copy)
    except wc.WorkingCopyExists:
        # Someone created it between our load and here. Impossible while we
        # hold the lock, so this means the state root is being edited by hand;
        # refusing is the only safe answer.
        raise _Resumed(f"a working copy for {family!r} appeared while this command was running; re-run it")
    return vol, copy, False


_COMMON = [
    click.option("--cache-dir", type=click.Path(), help="Local chunk cache directory."),
    click.option("--cache-size-mb", type=int, help="Cap the local chunk cache, in MiB."),
    click.option(
        "--transport",
        type=click.Choice(["auto", "nfs", "fuse"]),
        default="auto",
        show_default=True,
        help="How the filesystem reaches the kernel. auto means nfs on macOS, fuse elsewhere.",
    ),
    click.option(
        "--warmup",
        "warmup",
        multiple=True,
        metavar="PATH",
        help="Pull this path INSIDE the volume into the local cache before handing over "
        "(repeatable); `--warmup .` takes the whole volume. Relative to the mount point, so it "
        "names a subtree rather than the mount. Reads are on demand, so a cache miss with no "
        "network is an I/O error -- this is what makes a mount usable offline, and why it is a "
        "subtree: a volume can be far larger than you want on a laptop.",
    ),
    click.option(
        "--credentials",
        type=click.Choice(["auto", "scoped", "ambient"]),
        default="auto",
        show_default=True,
        help="Where the client's object-store credentials come from. auto serves them through a "
        "refreshing loopback endpoint (and scopes them to this volume where that is possible), so "
        "a mount outlives its credentials; scoped requires the scoping; ambient uses the "
        "environment as-is and cannot refresh.",
    ),
]


def _with_common(fn):
    for opt in reversed(_COMMON):
        fn = opt(fn)
    return fn


@mount.command("volume")
@click.argument("mountpoint", type=click.Path())
@click.option("--artifact", "artifact_name", help="Mount the volume this artifact names. The handle you would type.")
@click.option("--run", "run_name", help="Mount the volume a run published. Needs --action.")
@click.option("--action", "action_name", help="Which action of --run published it.")
@click.option("--op-name", help="Which volume, when one action published more than one.")
@click.option("--locator", help="Mount exactly this version: s3://…/metadata.json. Needs no control plane.")
@click.option("--version", "want_version", help="Which version of --artifact. Defaults to its latest.")
@click.option(
    "--read-only",
    "-r",
    is_flag=True,
    help="Mount the published version read-only. Needs only object-store READ, and does not fork.",
)
@click.option(
    "--no-fork",
    is_flag=True,
    help="Write to the resolved volume itself. Two writers on one volume corrupt it — be sure.",
)
@click.option("--fork-name", help="Name for the fork (default: `<volume>-<host>-<timestamp>`).")
@click.option(
    "--detach-artifact",
    is_flag=True,
    help="Do not let the fork inherit the artifact identity. By default it does, which is what "
    "makes the artifact name usable as a handle later; sealing publishes no artifact version "
    "either way.",
)
@click.option("--no-commit", is_flag=True, help="On exit, discard the writes instead of publishing them.")
@click.option(
    "--discard-local",
    is_flag=True,
    help="Throw away this machine's unsealed local work and start from the named version.",
)
@volume_ref_options
@_with_common
@click.pass_obj
def mount_volume(
    cfg,
    mountpoint: str,
    artifact_name: Optional[str],
    run_name: Optional[str],
    action_name: Optional[str],
    op_name: Optional[str],
    locator: Optional[str],
    want_version: Optional[str],
    read_only: bool,
    no_fork: bool,
    fork_name: Optional[str],
    detach_artifact: bool,
    no_commit: bool,
    discard_local: bool,
    region: Optional[str],
    cache_dir: Optional[str],
    cache_size_mb: Optional[int],
    transport: str,
    warmup: tuple,
    credentials: str,
    project: Optional[str],
    domain: Optional[str],
) -> None:
    """Mount a Union Volume at MOUNTPOINT.

    Say WHICH volume with exactly one of --artifact, --run (with --action), or
    --locator. MOUNTPOINT is the only positional.

    The volume is FORKED first by default, and the fork is what gets mounted —
    so writing through the mount cannot touch the version you named, and cannot
    collide with whatever else is using it. A fork copies no data: it snapshots
    the metadata index and advances the allocator counters, and the chunks stay
    shared copy-on-write. It does write a new version to the bucket, so it needs
    object-store WRITE; use --read-only if you only have read, or only want to
    look.

    On Ctrl-C the mount is drained, unmounted and published, and the new
    locator printed. --no-commit throws the writes away instead.

    Examples:

        # By artifact, which is the name you would normally use
        $ flyte mount volume ~/data --artifact my-dataset

        # A volume a run published
        $ flyte mount volume ~/vol --run my-run --action a0

        # A locator, with no control plane involved
        $ flyte mount volume ~/vol --locator s3://bucket/versions/ab/metadata.json

        # Look without writing anything, anywhere
        $ flyte mount volume ~/vol --run my-run --action a0 --read-only
    """
    if read_only and no_fork:
        raise click.UsageError("--read-only writes nothing already; --no-fork adds nothing.")
    # Parsed before anything else, so a bad command line gets the usage error
    # rather than an auth prompt. from_flags enforces exactly-one-of and that a
    # version is only asked for against an artifact.
    volume_ref = VolumeRef.from_flags(
        artifact_name=artifact_name,
        run_name=run_name,
        action_name=action_name,
        op_name=op_name,
        locator=locator,
        version=want_version,
    )
    volume_ref.connect(cfg, project=project, domain=domain)

    mp = Path(mountpoint).expanduser()
    mp.mkdir(parents=True, exist_ok=True)

    async def run() -> None:
        with output.status(f"[bold]Resolving[/] {volume_ref}\u2026"):
            resolved = (await volume_ref.resolve(region=region)).volume
        _refuse_block_on_macos(resolved)
        mode = "block" if resolved.block_size else "file"
        output.console().print(f"[green]Resolved[/] [bold]{resolved.name}[/] ({mode} mode)")

        from flyteplugins.union.io import _working_copy as wc

        with friendly_errors(volume_uri(resolved)):
            if not wc.is_supported() and not (read_only or no_fork):
                # No flock on this platform (Windows), so one-writer cannot be
                # guaranteed and there is no safe working copy. Mounting still
                # works exactly as it did before working copies existed, so say
                # what is missing and carry on rather than refusing.
                output.console().print(
                    "[yellow]No local working copy on this platform[/] "
                    "[dim](it needs flock); this mount will not be resumable.[/]"
                )

            if read_only or no_fork or not wc.is_supported():
                # None of these keeps a working copy. --read-only writes
                # nothing, --no-fork writes straight to a published version,
                # and a platform without flock cannot own one -- so there is no
                # local branch to resume and the published index is the right
                # thing to restore.
                if read_only:
                    vol = resolved
                elif no_fork:
                    vol = _writable(resolved)
                else:
                    # Unsupported platform: fork as the default path always
                    # has, just without recording anything to come back to.
                    name = fork_name or _default_fork_name(resolved.name)
                    with output.status(f"[bold]Forking[/] to {name!r}\u2026"):
                        vol = await resolved.fork(name, artifact=None if detach_artifact else ...)
                    output.console().print(f"[green]Forked[/] to [bold]{name}[/] [dim](no data copied)[/]")
                await _mount_and_hold(
                    vol,
                    mountpoint=mp,
                    commit=not no_commit,
                    transport=transport,
                    warmup=warmup,
                    credentials=credentials,
                    cache_dir=cache_dir,
                    cache_size_mb=cache_size_mb,
                )
                return

            family = resolved.family
            if not wc.is_safe_family(family):
                raise click.ClickException(f"volume {resolved.name!r} has a family name this client cannot use safely")

            # The lock is taken BEFORE anything is read, and held past teardown.
            # Everything that decides what to mount, and everything that acts
            # on that decision, is inside it.
            try:
                with wc.owned(family, purpose="mount", mount_path=str(mp)):
                    try:
                        vol, _copy, _resumed = await _open_working_copy(
                            resolved,
                            fork_name=fork_name,
                            detach_artifact=detach_artifact,
                            discard_local=discard_local,
                        )
                    except _Resumed as e:
                        raise click.ClickException(str(e)) from e

                    await _mount_and_hold(
                        vol,
                        mountpoint=mp,
                        commit=not no_commit,
                        transport=transport,
                        warmup=warmup,
                        credentials=credentials,
                        cache_dir=cache_dir or wc.cache_dir(family),
                        cache_size_mb=cache_size_mb,
                        meta_dir=wc.meta_dir(family),
                        on_existing_index="keep",
                        working_copy_family=family,
                    )
            except wc.WorkingCopyBusy as e:
                holder = e.holder
                where = f" at {holder.mount_path}" if holder and holder.mount_path else ""
                raise click.ClickException(
                    f"{resolved.name!r} is already mounted by this machine{where}.\n"
                    f"Stop it with: flyte unmount volume {family}"
                ) from e
            except wc.PlatformUnsupported as e:
                raise click.ClickException(str(e)) from e
            except wc.UnsafeFamily as e:
                raise click.ClickException(str(e)) from e

    asyncio.run(run())


# `flyte create volume` lives here rather than in its own module because the
# interesting part of creating one is mounting it: a declared volume has no
# published version until something writes and seals it, so create shares
# _mount_and_hold with the mount command above.


# --------------------------------------------------------------------------
# Where a new volume's bucket comes from
# --------------------------------------------------------------------------


class _BucketLookup(NamedTuple):
    """The three answers, kept apart.

    ``bucket`` when the control plane told us; ``reason`` when it did not, and
    the reason distinguishes "your org has no raw-data path configured" from
    "I could not ask" -- which want different things from the user and were
    previously the same silent failure.
    """

    bucket: Optional[str]
    reason: Optional[str]
    #: Set only when the source named one. A cluster pool's object store can be
    #: S3-compatible (MinIO, RustFS, R2), where the bucket URI alone does not
    #: say where to reach it -- a writable mount behind one fails without this.
    endpoint: Optional[str] = None


def _bucket_from_raw_data_path(raw: str, project: str, domain: str) -> str:
    """Turn a raw-data path into a volume bucket.

    A task's ``raw_data_path`` is rooted at an org-level prefix and then has
    ``/{project}/{domain}/`` appended; the project/domain settings value may be
    either form depending on the scope it is set at. So this strips from the
    marker when it is present and treats the value as the root when it is not,
    and appends this volume's own ``{project}/{domain}/volumes``. Mirrors
    ``_base_volume._default_bucket`` deliberately: a volume created from the
    CLI must land where a task's volume would.
    """
    raw = raw.rstrip("/")
    marker = f"/{project}/{domain}"
    idx = raw.find(marker + "/")
    if idx < 0 and raw.endswith(marker):
        idx = len(raw) - len(marker)
    root = raw[:idx] if idx >= 0 else raw
    return f"{root.rstrip('/')}/{project}/{domain}/volumes"


async def _bucket_from_control_plane() -> _BucketLookup:
    """Ask the control plane where this project/domain keeps its data.

    `Settings.storage.raw_data_path` is the same value a task would be given,
    scoped by org/domain/project, so a volume created from a laptop lands where
    a volume created inside a task lands. That is the point: the bucket decides
    where the bytes physically live, and it has to be one the user's task pods
    can reach, not one their laptop picked.

    Never raises. A new volume with an explicit ``--bucket`` must not start
    failing because a settings RPC is unavailable, so every failure comes back
    as a reason rather than an exception.
    """
    try:
        from flyte._initialize import get_client, get_init_config
        from flyteidl2.settings import settings_definition_pb2 as sd
        from flyteidl2.settings import settings_service_connect, settings_service_pb2
    except ImportError as e:  # pragma: no cover - a flyte without the service
        return _BucketLookup(None, f"this flyte SDK has no settings service ({e})")

    try:
        cfg = get_init_config()
    except Exception as e:
        return _BucketLookup(None, f"no control-plane connection is configured ({describe(e) or e})")
    if cfg is None:
        return _BucketLookup(None, "no control-plane connection is configured")

    project = getattr(cfg, "project", None)
    domain = getattr(cfg, "domain", None)
    if not project or not domain:
        return _BucketLookup(None, "no project/domain is configured, so there are no settings to read")

    try:
        client = get_client()
        # The ASYNC client, because `connect_kwargs()` is built for it --
        # every other service call in this package uses the same pair. The
        # Sync variant takes the same kwargs and then passes `timeout` to a
        # sync `Client.post()` that has no such parameter, which is how this
        # first shipped: "Client.post() got an unexpected keyword argument
        # 'timeout'".
        svc = settings_service_connect.SettingsServiceClient(**client.session_config.connect_kwargs())
        key = sd.SettingsKey(org=getattr(cfg, "org", "") or "", domain=domain, project=project)
        resp = await svc.get_settings(settings_service_pb2.GetSettingsRequest(key=key))
    except Exception as e:
        # Could not ask. Distinct from "it is not set" -- the user can fix one
        # by configuring their org and the other by checking their connection,
        # and telling them the wrong one wastes their time.
        return _BucketLookup(None, f"could not read settings from the control plane ({describe(e) or e})")

    settings = resp.settingsRecord.settings

    # In preference order, with the reason each one is acceptable:
    #
    # 1. `storage.raw_data_path` is exactly what a task is given, so a volume
    #    created here lands where a task's volume lands. That equivalence is
    #    the whole point, which is why it comes first.
    # 2. `run.run_base_dir` is where this org keeps its run metadata. It is not
    #    the task data path, but it is storage the org owns and the tasks can
    #    reach, which is the property that actually matters -- and a volume
    #    derived from it still gets its own `/project/domain/volumes` subtree
    #    rather than being mixed in with run metadata.
    #
    # `SETTING_STATE_INHERIT` is reported by `get_settings` only when nothing
    # in the scope chain supplied a value: a value inherited from a parent
    # comes back as VALUE with that parent's `scope_level`, as the demo org's
    # does. So INHERIT here really does mean unset everywhere, not "look
    # higher" -- which is why a second source is needed rather than a second
    # query.
    candidates = (
        ("storage.raw_data_path", settings.storage.raw_data_path),
        ("run.run_base_dir", settings.run.run_base_dir),
    )

    states = []
    for label, setting in candidates:
        if setting.state == sd.SETTING_STATE_VALUE and setting.string_value:
            return _BucketLookup(_bucket_from_raw_data_path(setting.string_value, project, domain), None)
        states.append(f"{label}={sd.SettingState.Name(setting.state)}")

    # 3. The cluster pool's own object store -- which is what the control
    #    plane itself falls back to when no setting is present. Reached
    #    entirely through user-facing API: the effective queue for this
    #    project/domain names a pool, and the pool names its store.
    # `run.default_queue` is the queue this project/domain actually runs on,
    # resolved through the same inheritance as the paths above. It is what
    # makes the queue hop below possible at all: `resolve_queue` resolves a
    # queue you NAME, so without this there is no name to give it.
    dq = settings.run.default_queue
    queue_name = dq.string_value if dq.state == sd.SETTING_STATE_VALUE else ""
    states.append(f"run.default_queue={sd.SettingState.Name(dq.state)}")

    pool = await _bucket_from_cluster_pool(
        client,
        org=getattr(cfg, "org", "") or "",
        project=project,
        domain=domain,
        queue_name=queue_name,
    )
    if pool.bucket:
        return pool

    return _BucketLookup(
        None,
        f"this project/domain has no storage location configured in its settings ({', '.join(states)}), "
        f"and {pool.reason}",
    )


async def _bucket_from_cluster_pool(
    client, *, org: str, project: str, domain: str, queue_name: str = ""
) -> _BucketLookup:
    """The object store of the cluster pool this project/domain runs on.

    This is the control plane's own default when nothing is configured, so it
    is the right last resort rather than a guess. The whole chain is
    user-facing: ``Settings.run.default_queue`` names the queue this
    project/domain runs on, ``resolve_queue`` resolves that NAME to a queue,
    the queue names a ``cluster_pool_name``, and the pool's
    ``config.object_store_ref`` names the store. No admin surface is involved,
    which is what rules out ``ClusterConfig.metadata_bucket`` -- that lives in
    the cluster *health* definitions.

    If the queue cannot be resolved, the pools themselves may still give one
    answer: what matters is not how many pools there are but how many distinct
    stores they name. All naming the same one is unambiguous and is used --
    whichever pool a task lands on, the bytes go to the same place. Only pools
    that genuinely disagree are a refusal, because then "the pool's store" has
    no single answer and picking one would be a guess about where someone's
    data goes.

    Carries the store's ``endpoint`` through as well, because a pool's store
    can be S3-compatible and a writable mount behind one fails without it.
    """
    try:
        from flyteidl2.settings import settings_definition_pb2 as sd

        from flyteplugins.union.internal.clusterpool import payload_pb2 as pool_pb
        from flyteplugins.union.internal.clusterpool.clusterpool_connect import ClusterPoolServiceClient
        from flyteplugins.union.internal.common import identifier_pb2, list_pb2
        from flyteplugins.union.internal.queue import queue_pb2
        from flyteplugins.union.internal.queue.queue_connect import QueueServiceClient
    except ImportError as e:  # pragma: no cover
        return _BucketLookup(None, f"this client cannot read cluster pools ({e})")

    ck = client.session_config.connect_kwargs()
    psvc = ClusterPoolServiceClient(**ck)

    def _from(pool) -> Optional[_BucketLookup]:
        ref = pool.config.object_store_ref
        if not ref.uri:
            return None
        return _BucketLookup(_bucket_from_raw_data_path(ref.uri, project, domain), None, ref.endpoint or None)

    # The queue names the pool, which is exact rather than inferred. Why it did
    # not answer matters to the message below: "no queue is configured here",
    # "that queue names no pool" and "I could not reach the queue service" are
    # a fact, a fact and an unknown, and they want different things from the
    # reader.
    #
    # `queue_name` is REQUIRED by `ResolveQueueRequest` -- it resolves a queue
    # you name, it does not report the effective queue for a project/domain.
    # Sending only a `setting_key` made this hop fail 100% of the time with
    #     validation error: queue_name: must be at least 1 characters
    # and an `except Exception: pass` turned that into the confident
    # "no queue to choose between them". It never once succeeded.
    if not queue_name:
        queue_reason = "no default queue is configured for this project/domain"
    else:
        queue_reason = f"queue {queue_name!r} names no cluster pool"
        try:
            qsvc = QueueServiceClient(**ck)
            rq = await qsvc.resolve_queue(
                queue_pb2.ResolveQueueRequest(
                    queue_name=queue_name,
                    setting_key=sd.SettingsKey(org=org, project=project, domain=domain),
                )
            )
            name = rq.queue.spec.cluster_pool_name
            if name:
                got = await psvc.get(
                    pool_pb.GetRequest(id=identifier_pb2.ClusterPoolIdentifier(organization=org, name=name))
                )
                found = _from(got.cluster_pool)
                if found is not None:
                    return found
                return _BucketLookup(None, f"cluster pool {name!r} names no object store")
        except Exception as e:
            queue_reason = f"queue {queue_name!r} could not be resolved ({describe(e) or e})"

    try:
        resp = await psvc.list(pool_pb.ListRequest(organization=org, request=list_pb2.ListRequest(limit=50)))
        pools = [p for p in resp.cluster_pools if p.config.object_store_ref.uri]
    except Exception as e:
        return _BucketLookup(None, f"its cluster pools could not be read ({describe(e) or e})")

    if not pools:
        return _BucketLookup(None, "no cluster pool of this org names an object store")

    # Several pools are ambiguous only if they *disagree*. An org whose pools
    # all name one store has a single answer that does not depend on the choice
    # we could not make: whichever pool a task lands on, its bytes go to the
    # same place, so that store is by construction one the user's tasks reach.
    # Refusing there taught the reader nothing they could act on.
    stores: dict[tuple[str, str], list[str]] = {}
    for p in pools:
        ref = p.config.object_store_ref
        stores.setdefault((ref.uri, ref.endpoint), []).append(p.id.name)
    if len(stores) == 1:
        return _from(pools[0]) or _BucketLookup(None, "its cluster pools name no object store")

    names = ", ".join(sorted(p.id.name for p in pools))
    uris = ", ".join(sorted(uri for uri, _ in stores))
    return _BucketLookup(
        None,
        f"this org has several cluster pools ({names}) naming {len(stores)} different object "
        f"stores ({uris}), and {queue_reason}, so which one to use is ambiguous",
    )


@click.command("volume")
@click.argument("name")
@click.option("--bucket", help="Object-store bucket URI (s3://..., gs://..., abfss://...).")
@click.option(
    "--storage",
    type=click.Choice(["s3", "gs", "wasb"]),
    help="Object-store backend. Inferred from the bucket scheme (s3:// gs:// abfs(s)://); "
    "pass it only to override. These three are all a Volume supports.",
)
@click.option(
    "--region",
    help="Object-store region. Derived from AWS_REGION when omitted, which is wrong whenever the "
    "bucket lives somewhere else — S3 then answers PermanentRedirect.",
)
@click.option(
    "--endpoint",
    help="Object-store endpoint, for an S3-compatible store (MinIO, Cloudflare R2) with --storage s3.",
)
@click.option(
    "--size",
    help="Make a BLOCK volume of this size (e.g. 64G): one sparse ext4 image instead of files.",
)
@click.option(
    "--mount",
    "mountpoint",
    type=click.Path(),
    help="Mount it here and hold until Ctrl-C, then publish. Without this, an empty version is published.",
)
@click.option("--metadata-prefix", help="Where new versions are written (default: `<bucket>/versions`).")
@click.option("--artifact", help="Register it in the artifact registry under this name.")
@click.option("--no-commit", is_flag=True, help="On exit, discard instead of publishing.")
@click.option(
    "--project",
    help="Project whose settings name the bucket. Defaults to the CLI config; unused with --bucket.",
)
@click.option(
    "--domain",
    help="Domain whose settings name the bucket. Defaults to the CLI config; unused with --bucket.",
)
@_with_common
@click.pass_obj
def create_volume(
    cfg,
    name: str,
    bucket: Optional[str],
    storage: Optional[str],
    region: Optional[str],
    endpoint: Optional[str],
    size: Optional[str],
    mountpoint: Optional[str],
    metadata_prefix: Optional[str],
    artifact: Optional[str],
    no_commit: bool,
    cache_dir: Optional[str],
    cache_size_mb: Optional[int],
    transport: str,
    warmup: tuple,
    credentials: str,
    project: Optional[str],
    domain: Optional[str],
) -> None:
    """Create a Union Volume, and optionally mount it.

    A declared volume has no published version until something writes and seals
    it, so this always mounts: with --mount it hands you the mount point and
    publishes on Ctrl-C; without, it mounts to a temporary directory and
    publishes an empty version straight away, so you get a locator to mount
    later.

    NOT resumable, unlike `flyte mount volume`. A volume declared here has no
    published version yet, so there is no version to fork and come back to: if
    this process dies before the mount is sealed, the writes are still in the
    local metadata store but nothing adopts them. Use `flyte create volume`
    without --mount, then `flyte mount volume`, for a session you can resume.

    Examples:

        # Create one and start using it
        $ flyte create volume scratch --bucket s3://my-bucket/volumes --mount ~/scratch

        # Create an empty one and just take the locator
        $ flyte create volume scratch --bucket s3://my-bucket/volumes

    """
    import tempfile

    # Resolved out here, not inside run(): touching pathlib in an async body
    # trips ASYNC240, and a mkdir is blocking anyway.
    mp = None
    if mountpoint:
        mp = Path(mountpoint).expanduser()
        mp.mkdir(parents=True, exist_ok=True)

    if size and sys.platform == "darwin":
        raise click.ClickException(
            "--size makes a block volume (one ext4 image), which cannot be mounted on macOS: "
            "no ext4 driver and no loop device to attach it to. Create it from Linux, or omit "
            "--size for a file-mode volume, which mounts here fine."
        )

    # With no --bucket the bucket comes from config later, so only the region
    # and a profile can be prepared up front; with one, fail now if we cannot read it.
    if bucket:
        ensure_access(bucket, region=region)
    else:
        align_region(region)
        resolve_aws_profile()

    if bucket is None:
        # Initialized only when we actually need to ask the control plane
        # something. With an explicit --bucket this command touches no control
        # plane at all, and should keep working for someone who has not
        # configured one.
        cfg.init(project=project, domain=domain)

    # Filled in by run() once discovery has answered, so the error handler
    # around it can name the bucket it failed on and say where it came from.
    # Both are unknown when that handler is entered.
    resolution: dict = {"bucket": bucket, "discovered": False}

    async def run() -> None:
        from flyteplugins.union.io import Volume

        resolved_bucket = bucket
        resolved_endpoint = endpoint
        if resolved_bucket is None:
            # Ask the control plane rather than making the user know where
            # their org keeps its data. The answer is the same raw-data path a
            # task would be given, so a volume created here lands where a
            # volume created in a task lands.
            found = await _bucket_from_control_plane()
            if found.bucket:
                resolved_bucket = found.bucket
                resolution.update(bucket=found.bucket, discovered=True)
                if resolved_endpoint is None and found.endpoint:
                    # A cluster pool's store can be S3-compatible, where the
                    # bucket URI alone does not say where to reach it. An
                    # explicit --endpoint still wins.
                    resolved_endpoint = found.endpoint
                where = f" at {found.endpoint}" if found.endpoint else ""
                output.console().print(
                    f"[dim]Using the bucket this project/domain stores data in: {found.bucket}{where}[/]"
                )
                # The same check an explicit --bucket gets. A bucket the
                # control plane named is not automatically one this machine's
                # credentials can reach, and finding that out now beats
                # finding out halfway through a mount.
                ensure_access(found.bucket, region=region)
            else:
                raise click.ClickException(
                    f"A new volume needs a bucket, and {found.reason}.\n\n"
                    "Give it one explicitly:\n"
                    f"  flyte create volume {name} --bucket s3://my-bucket/volumes\n\n"
                    "or set $UNION_VOLUME_BUCKET for this shell.\n\n"
                    "The lasting fix is to configure this org's storage settings, which is also "
                    "what every task reads -- a tenant with no raw-data path set has nothing this "
                    "command can discover. A volume's bucket decides where its bytes physically "
                    "live, so it has to be one your tasks can reach, which is why this does not "
                    "guess at one."
                )

        kw = {
            "bucket": resolved_bucket,
            "metadata_prefix": metadata_prefix,
            "artifact": artifact,
            "storage": storage,
            "region": region,
            "endpoint": resolved_endpoint,
        }
        if size:
            from flyteplugins.union.io._block_volume import BlockVolume

            vol = BlockVolume.new(name, size=size, **kw)
            output.console().print(
                f"[green]Declared[/] block volume [bold]{name}[/] ({size}) "
                "[dim]— the image is created sparse on first mount[/]"
            )
        else:
            vol = Volume.new(name, **kw)
            output.console().print(f"[green]Declared[/] volume [bold]{name}[/]")

        if mp is not None:
            await _mount_and_hold(
                vol,
                mountpoint=mp,
                commit=not no_commit,
                transport=transport,
                warmup=warmup,
                credentials=credentials,
                cache_dir=cache_dir,
                cache_size_mb=cache_size_mb,
            )
            return

        # No mount point: publish an empty version so a locator exists. The
        # temporary directory is only a mount point — nothing of the volume
        # lives in it, so losing it loses nothing.
        with tempfile.TemporaryDirectory(prefix="flyte-create-volume-") as tmp:
            with output.status(f"[bold]Publishing[/] an empty version of {name!r}…"):
                await vol.mount(
                    mount_path=tmp,
                    transport=transport,
                    credentials=credentials,
                    cache_dir=cache_dir,
                    log_path=vol._default_log_path(),
                )
                try:
                    ro = await vol.finalize(publish_artifact=bool(artifact))
                except BaseException:
                    # Unmount before the directory is removed: deleting it while
                    # still mounted would delete through the mount.
                    await vol.abandon()
                    raise
            output.locator_panel("Created", ro.locator, f"~/{name}")

    def _discovered_bucket_note() -> Optional[str]:
        """What an access failure on a *discovered* bucket means, which is not
        what it means on one the user chose.

        The lookup promises a bucket the org's **tasks** can reach -- that is
        the property a volume needs, since tasks are what mount it. A laptop
        is a different access domain: a dataplane's metadata bucket is
        routinely unreadable from one. So "use a profile or role that does" is
        only half the advice here; the other half is that another bucket is a
        legitimate answer.
        """
        if not resolution["discovered"]:
            return None
        return (
            "\n\nThis bucket was discovered from your org's settings, so it is where this "
            "project/domain's tasks keep their data -- not necessarily somewhere your local "
            "credentials can reach. If you cannot get access to it, pass a bucket you can "
            f"reach instead:\n  flyte create volume {name} --bucket s3://my-bucket/volumes"
        )

    with friendly_errors(lambda: resolution["bucket"], note=_discovered_bucket_note):
        asyncio.run(run())


def _is_missing_control_file(output: str) -> bool:
    """Whether a client command failed for want of the in-mount control file.

    Not an error worth showing a user: it means the mount is served over NFS,
    where that file does not exist, and there is a different way to do the job.
    """
    return ".control" in output and "no such file" in output


def _warm_by_reading(targets: list, *, threads: int = 16) -> tuple:
    """Warm the cache by plainly READING the files, in parallel.

    ``juicefs warmup`` is the better tool -- it is the client's own parallel
    fetch -- but it drives the mount through its ``.control`` file, and the NFS
    transport does not serve that file (the same reason a commit cannot happen
    while an NFS mount is live). On macOS, which is exactly where offline
    matters most, warmup is therefore not available at all.

    Reading is: a read through the mount populates the chunk cache by
    definition, whatever the transport. Slower and dumber than the client's
    prefetch, and it is the difference between "works on a plane" and "does
    not".
    """
    import concurrent.futures

    files = []
    for t in targets:
        p = Path(t)
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            files.extend(f for f in p.rglob("*") if f.is_file())

    read_bytes = 0
    failures = 0

    def _read(f: Path) -> int:
        try:
            with open(f, "rb") as fh:
                n = 0
                while True:
                    chunk = fh.read(4 << 20)
                    if not chunk:
                        return n
                    n += len(chunk)
        except OSError:
            return -1

    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as pool:
        for got in pool.map(_read, files):
            if got < 0:
                failures += 1
            else:
                read_bytes += got
    return len(files), read_bytes, failures


async def _warm_cache(vol, mount_path: Path, targets: tuple) -> None:
    """Pull ``targets`` into the local chunk cache before handing over.

    This is what makes a mount usable with no network: a cache miss offline is
    an I/O error, so "I will be on a plane" has to mean "fetch this subtree
    first". Relative targets resolve inside the mount, which is how anyone
    would write them.

    Never fatal. A warm cache is an optimisation, and failing a mount that
    works because a prefetch did not would be a worse trade than a slow first
    read.
    """
    backend = vol._backend()
    paths = []
    for t in targets:
        p = Path(t)
        paths.append(str(p if p.is_absolute() else mount_path / p))
    click.echo(f"warming the cache for {', '.join(paths)}…")
    ok, out = await backend.warmup(paths)
    tail = "\n".join(line for line in out.strip().splitlines()[-3:])
    if ok:
        click.echo(tail or "warmed.")
        return
    if _is_missing_control_file(out):
        # Expected on the NFS transport, which is every macOS mount: warmup
        # talks to the mount's .control file and the NFS server does not serve
        # it. Read the files instead -- slower, but it is a cache either way.
        files, read_bytes, failures = await asyncio.to_thread(_warm_by_reading, paths)
        click.echo(f"warmed by reading {files} file(s), {read_bytes / 1e6:.1f} MB")
        if failures:
            click.secho(f"  {failures} file(s) could not be read", fg="yellow")
        return
    click.secho(f"warmup did not finish: {tail}", fg="yellow")
    click.echo("The mount is up; uncached reads will fetch on demand (and fail if offline).")


@click.group("warmup")
def warmup_group() -> None:
    """Fill (or inspect) the local cache of a mounted Volume."""


@warmup_group.command("volume")
@click.argument("mountpoint", type=click.Path(exists=True, file_okay=False))
@click.argument("paths", nargs=-1)
@click.option("--check", is_flag=True, help="Report what is cached instead of fetching it.")
@click.option("--threads", type=int, default=50, show_default=True, help="Concurrent workers.")
def warmup_volume(mountpoint: str, paths: tuple, check: bool, threads: int) -> None:
    """Pull a mounted Volume's data into the local cache, for working offline.

    MOUNTPOINT is a volume that is already mounted (by `flyte mount volume`, in
    another terminal). PATHS are relative to it; with none, the whole volume.

    Reads are served on demand, so a mount needs the network for anything it
    has not already cached -- and an uncached read with no network is an I/O
    error, not a slow read. This is how you get ahead of that before a flight.

    \b
    Everything:
      flyte warmup volume ~/vol
    \b
    One subtree, and then ask how much of it is actually local:
      flyte warmup volume ~/vol datasets/train
      flyte warmup volume ~/vol datasets/train --check
    """
    from flyteplugins.union.io._internal._juicefs import JuiceFSVolumeBackend

    mp = Path(mountpoint).expanduser()
    targets = [str(mp / p) if not Path(p).is_absolute() else p for p in paths] or [str(mp)]

    async def run() -> None:
        backend = JuiceFSVolumeBackend()
        if not backend.is_mounted(str(mp)) and not backend.is_nfs_mounted(str(mp)):
            raise click.ClickException(
                f"{mp} is not a mounted volume. warmup drives the mounted filesystem (not the "
                f"metadata), so the mount has to be up: start it with `flyte mount volume`."
            )
        click.echo(("checking" if check else "warming") + f" {', '.join(targets)}…")
        ok, out = await backend.warmup(targets, threads=threads, check=check)
        if ok:
            click.echo(out.strip() or ("checked." if check else "warmed."))
            return
        if _is_missing_control_file(out):
            if check:
                raise click.ClickException(
                    "--check needs the client's control file, which an NFS mount (every macOS "
                    "mount) does not serve. Warm without --check, which reads the files instead."
                )
            files, read_bytes, failures = await asyncio.to_thread(_warm_by_reading, targets, threads=threads)
            click.echo(f"warmed by reading {files} file(s), {read_bytes / 1e6:.1f} MB")
            if failures:
                raise click.ClickException(f"{failures} file(s) could not be read")
            return
        click.echo(out.strip())
        raise click.ClickException("warmup did not complete; see the client output above.")

    asyncio.run(run())
