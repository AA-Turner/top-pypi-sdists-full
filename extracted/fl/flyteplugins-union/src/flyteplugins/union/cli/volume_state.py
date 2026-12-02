"""``flyte status volume``, ``flyte unmount volume``, ``flyte forget volume``.

The three commands that look at, stop, and remove a local working copy.

Two of them write nothing at all. ``status`` reads the descriptor, tries the
lock, and stats two directories; ``unmount`` sends a signal and waits for the
lock to be released. Neither can corrupt anything, because neither mutates
shared state -- which is the point of deriving "is it mounted?" and "is there
unsealed work?" from the filesystem rather than storing them.

``forget`` is the only one that deletes, and it refuses to do so while a mount
holds the copy or while the copy holds unsealed work, unless the user says
``--discard`` in so many words.
"""

from __future__ import annotations

from typing import Optional

import rich_click as click

from flyteplugins.union.cli import _output as output
from flyteplugins.union.io import _working_copy as wc


@click.group("status")
def status_group() -> None:
    """Show what this machine is holding locally."""


@click.group("unmount")
def unmount_group() -> None:
    """Stop a mount this machine is serving."""


@click.group("forget")
def forget_group() -> None:
    """Remove local state for a volume."""


def _checked(name: str) -> str:
    """A user-supplied name, refused early if it is not a usable family.

    These commands interpolate the name into a path and then delete
    recursively, so the check belongs before anything touches the filesystem.
    `_working_copy.copy_dir` enforces it too; this exists so the user sees a
    sentence rather than a traceback.
    """
    if not wc.is_safe_family(name):
        raise click.ClickException(
            f"{name!r} is not a usable volume name here: it would resolve outside the local state directory."
        )
    return name


def _describe(copy: wc.WorkingCopy) -> "tuple[str, str, str]":
    """The three facts worth printing: where it is, who holds it, what is at risk."""
    holder = wc.owner(copy.family)
    if holder is None:
        mounted = "[dim]not mounted[/]"
    elif holder.mount_path:
        mounted = f"[green]mounted[/] at {holder.mount_path} [dim](pid {holder.pid})[/]"
    else:
        mounted = f"[green]in use[/] [dim](pid {holder.pid or '?'})[/]"

    if wc.has_unsealed_work(copy.family):
        staged = wc.staged_bytes(copy.family)
        at_risk = "[yellow]unsealed work on this machine[/]"
        if staged:
            at_risk += f" [dim]({wc.human_bytes(staged)} not yet uploaded)[/]"
    else:
        at_risk = "[dim]nothing unsealed[/]"

    cached = wc.human_bytes(wc.cache_bytes(copy.family))
    return mounted, at_risk, cached


@status_group.command("volume")
@click.argument("name", required=False)
def status_volume(name: Optional[str]) -> None:
    """Show local working copies, or just the one NAME resolves to.

    Reads only. Whether a copy is mounted is answered by trying its lock rather
    than by looking for a recorded process id, so a mount whose process was
    killed shows as not mounted without anything having to clean up after it.
    """
    if name:
        _checked(name)
    copies = [c for c in (wc.find(name),) if c is not None] if name else wc.list_all()
    # Listed separately because `load()` cannot parse them, and leaving them
    # out entirely would tell someone "no local working copies" while a
    # directory of their unsealed work sits on disk.
    unreadable = [f for f in wc.unreadable_families() if not name or f == name]
    if name and not copies and not unreadable:
        raise click.ClickException(f"no local working copy matches {name!r}.")
    if not copies and not unreadable:
        output.console().print(
            "[dim]No local working copies.[/] One is created the first time you run [bold]flyte mount volume[/]."
        )
        return

    console = output.console()
    for copy in copies:
        mounted, at_risk, cached = _describe(copy)
        lines = [
            f"[bold]{copy.handle}[/]  [dim]fork {copy.fork_name}[/]",
            f"  {mounted}",
            f"  {at_risk}",
            f"  [dim]cached {cached} · {copy.storage.describe()}[/]",
        ]
        # highlight=False throughout: rich's auto-highlighter colours every
        # number and path fragment it finds, which turns a dim one-line summary
        # into speckled confetti -- "2026-10-19T06:11:25Z" arrives as five
        # differently-coloured pieces. Only visible by looking at the rendered
        # output, which is why asserting on substrings was not enough.
        for line in lines:
            console.print(line, highlight=False)
        console.print()

    for family in unreadable:
        dirty, what = wc.unsealed_work(family)
        work = f" [yellow]with {what}[/]" if dirty else ""
        console.print(f"[bold]{family}[/]  [dim]unreadable descriptor[/]{work}", highlight=False)
        holder = wc.owner(family)
        if holder is not None:
            # Without this the row advertises `forget --discard`, which would
            # then refuse as busy with no hint why -- the user is sent to a
            # command that cannot work yet.
            where = f" at {holder.mount_path}" if holder.mount_path else ""
            console.print(
                f"  [green]in use{where}[/] [dim](pid {holder.pid or '?'}); stop it first:[/]\n"
                f"  [dim]flyte unmount volume {family}[/]",
                highlight=False,
            )
        else:
            console.print(
                "  [dim]written by a different version of this client. Upgrade to read it, or:[/]\n"
                f"  [dim]flyte forget volume {family} --discard[/]",
                highlight=False,
            )
        console.print()

    # Printed after the list, not inside it: a terminal does not make links
    # clickable inside a table cell.
    console.print(f"[dim]Local state lives in {wc.state_root()}[/]", highlight=False)


@unmount_group.command("volume")
@click.argument("name")
@click.option("--timeout", type=float, default=120.0, show_default=True, help="Seconds to wait for it to stop.")
def unmount_volume(name: str, timeout: float) -> None:
    """Ask the process serving NAME to unmount it, and wait.

    The mount does on the way out whatever it was told to do when it started
    (publish by default, or discard with ``--no-commit``). This command carries
    no disposition of its own on purpose: an instruction passed between
    processes through a file is shared mutable state, and the version of this
    that had one could be changed after the mount had read it.
    """
    _checked(name)
    copy = wc.find(name)
    family = copy.family if copy is not None else name
    holder = wc.owner(family)
    if holder is None:
        # "No CLI holds the lock" is not "nothing is mounted". A SIGKILLed CLI
        # drops `copy.lock` and leaves its juicefs client running, still
        # serving the mount and still holding the metadata store -- so this
        # answered "nothing is mounting" about a live mount, which is both
        # wrong and a dead end. It still cannot stop it: this asks a CLI to
        # stop, publishing is the CLI's job, and an orphaned client cannot
        # publish by itself. But it can say so.
        if wc.store_lock_state(family) == "held":
            pid = wc.store_lock_holder(family)
            stale = wc.read_owner(family)
            where = f" at {stale.mount_path}" if stale is not None and stale.mount_path else ""
            raise click.ClickException(
                f"{name!r} has no CLI to ask, but a juicefs client"
                + (f" (pid {pid})" if pid else "")
                + f" from an earlier mount is still serving it{where}.\n"
                "That mount's CLI was killed and the client outlived it. This command stops a CLI, "
                "and publishing is the CLI's job, so there is nothing here to ask.\n\n"
                "Your unpublished work is safe in the local index. Stop the client, then mount "
                "again -- the resume picks the work up and Ctrl-C publishes it:\n"
                + (f"  kill {pid}\n" if pid else "  # find it with: pgrep -f 'juicefs mount'\n")
                + f"  flyte status volume {name}"
            )
        raise click.ClickException(
            f"nothing is mounting {name!r}.\nLocal state, if any, is still there; see: flyte status volume {name}"
        )

    try:
        # Pass the holder we actually observed: if it exited and a new mount
        # took the lock in between, this refuses instead of stopping the new one.
        signalled = wc.request_stop(family, expect=holder)
    except wc.OwnerChanged as e:
        raise click.ClickException(f"{e!s}\n\nRe-run this command if you meant to stop the one running now.") from e
    if signalled is None:
        raise click.ClickException(f"{name!r} stopped on its own while this command was starting; nothing to do.")

    where = f" at {signalled.mount_path}" if signalled.mount_path else ""
    with output.status(f"[bold]Stopping[/] {name!r}{where}…"):
        released = wc.wait_until_released(family, timeout=timeout)

    if not released:
        raise click.ClickException(
            f"{name!r} has not released its lock after {timeout:.0f}s (pid {signalled.pid}).\n"
            "It may still be publishing. Check again with: flyte status volume " + name
        )
    output.console().print(f"[green]Stopped[/] {name!r}.")
    if wc.has_unsealed_work(family):
        output.console().print(
            "[yellow]There is still unsealed work on this machine[/] "
            "[dim](the mount exited without publishing); the next mount resumes it.[/]"
        )


@forget_group.command("volume")
@click.argument("name")
@click.option(
    "--discard",
    is_flag=True,
    help="Also throw away unsealed local work. This cannot be undone.",
)
def forget_volume(name: str, discard: bool) -> None:
    """Remove this machine's local state for NAME.

    Refuses while a mount holds it, and refuses when it holds work that was
    never sealed unless ``--discard`` says otherwise. Both checks run inside
    the same lock as the delete, so a mount that starts in between cannot make
    either of them stale.
    """
    _checked(name)
    copy = wc.find(name)
    if copy is None:
        # `find` goes through `load`, so it cannot see a copy whose descriptor
        # this client cannot parse -- and that is exactly the copy someone
        # needs this command for. Fall back to the family directory, which is
        # the one escape hatch out of an unreadable descriptor.
        if wc.descriptor_state(name) == "unreadable":
            if not discard:
                raise click.ClickException(
                    str(wc.UnreadableDescriptor(name, wc.descriptor_path(name), has_work=wc.has_unsealed_work(name)))
                    + "\n\nUpgrade this client to read it, or lose it:\n"
                    + f"  flyte forget volume {name} --discard"
                )
            try:
                with wc.owned(name, purpose="forget"):
                    wc.abandon_unreadable(name)
            except wc.WorkingCopyBusy as e:
                raise click.ClickException(f"{name!r} is in use; stop it first.") from e
            output.console().print(
                f"[green]Forgot[/] {name!r} (its descriptor was unreadable, so both it and the "
                "local store were removed). [dim]Nothing in the object store was touched.[/]"
            )
            return
        raise click.ClickException(f"no local working copy matches {name!r}.")

    try:
        wc.forget(copy.family, discard=discard)
    except wc.WorkingCopyBusy as e:
        holder = e.holder
        where = f" at {holder.mount_path}" if holder and holder.mount_path else ""
        raise click.ClickException(
            f"{name!r} is mounted{where} and cannot be forgotten.\nStop it first: flyte unmount volume {name}"
        ) from e
    except wc.WorkingCopyDirty as e:
        raise click.ClickException(
            f"{name!r} holds work that was never published.\n\n"
            f"  Publish it:  flyte mount volume <dir> {copy.naming_flags}  (then Ctrl-C)\n"
            f"  Or lose it:  flyte forget volume {name} --discard\n\n"
            f"  {e.path}"
        ) from e
    except wc.PlatformUnsupported as e:
        raise click.ClickException(str(e)) from e
    except wc.UnsafeFamily as e:
        # Reachable through a descriptor's own `family` field, not only
        # through the argument -- so catching it at the edge is not enough.
        raise click.ClickException(str(e)) from e

    output.console().print(f"[green]Forgot[/] {name!r}. [dim]Nothing in the object store was touched.[/]")
