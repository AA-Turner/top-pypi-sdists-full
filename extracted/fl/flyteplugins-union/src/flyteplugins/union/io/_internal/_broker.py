"""Client for the uvol mount broker (unprivileged FUSE mounts).

When the task pod carries a broker channel volume (a CSI ephemeral volume
served by the node's mount broker; see unionai/cloud nodeobserver/pkg/broker),
volumes mount WITHOUT any privileges: the broker has already premounted a
server-less FUSE channel inside the pod, and a stock ``juicefs mount`` adopts
it by fetching the fd over the channel's ``jfs-comm.sock`` (juicefs's native
``JFS_SUPER_COMM`` handoff protocol) instead of calling mount(2).

The pod discovers the channel through ``$UVOL_CHANNEL_DIR`` (set by the pod
spec alongside the CSI volume). Layout inside it::

    ctl/broker.sock        control verbs (M/U/B/R) — this module speaks M/U
    ctl/jfs-comm.sock      main channel fd handoff (consumed by juicefs)
    mnt/                   main premounted channel (first mount uses this)

Additional concurrent mounts request runtime channels over the control
socket ('M' + subpath → new premount + its own jfs-comm socket).

Everything here degrades to ``None``/no-op when no channel volume is
present, so the legacy privileged mount path keeps working unchanged.
"""

from __future__ import annotations

import errno
import logging
import os
import socket
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from flyteplugins.union.errors import VolumeMountError

_logger = logging.getLogger(__name__)

CHANNEL_DIR_ENV = "UVOL_CHANNEL_DIR"
# CSI driver name the node mount broker registers (unionai/cloud
# nodeobserver mount broker). Task pods reference it in an ephemeral CSI
# volume; the broker premounts a FUSE channel there for the pod to adopt.
BROKER_CSI_DRIVER = "volumes.union.ai"
DEFAULT_CHANNEL_DIR = "/uvol"
_MAIN_SUBPATH = "mnt"
_STATUS_OK = 0


@dataclass(frozen=True)
class BrokerChannel:
    """One premounted FUSE channel leased from the broker."""

    mount_dir: str  # premounted directory juicefs serves (and files appear in)
    comm_sock: str  # JFS_SUPER_COMM socket for the juicefs client
    subpath: str  # channel name inside the channel volume
    is_main: bool  # main channels are torn down by NodeUnpublish, not 'U'


def channel_dir() -> Optional[str]:
    """The pod's broker channel volume, or ``None`` (legacy mount path)."""
    d = os.environ.get(CHANNEL_DIR_ENV)
    if not d:
        return None
    if not os.path.exists(os.path.join(d, "ctl", "broker.sock")):
        _logger.warning(
            "[broker] $%s=%s set but ctl/broker.sock is missing; falling back to the privileged mount path",
            CHANNEL_DIR_ENV,
            d,
        )
        return None
    return d


# The main channel can serve exactly one mount; hand it out once per process
# and lease runtime channels for the rest.
_main_claimed: set = set()
# Channel volumes whose main superblock is dead: its FUSE connection was
# aborted (by the broker's auto-abort, or by retire) and only NodeUnpublish
# can tear it down, so it must never be adopted again in this pod.
_main_dead: set = set()
_claim_lock = threading.Lock()


def main_channel_dead(mount_dir: str, timeout: float = 2.0) -> bool:
    """Bounded check for an aborted main premount.

    An aborted FUSE superblock answers every request at once with
    ``ENOTCONN``; a healthy premount that no client has adopted yet blocks
    (the request queues until a server reads the fd). So an immediate error
    means dead, and both success and a timeout mean usable. The probe runs on
    a daemon thread and is abandoned on timeout — it either completes when a
    server appears or dies with the pod, harmlessly.

    It must be ``statvfs`` and not ``stat``. A mount is mounted with
    ``--attr-cache`` (60 s for a workspace's home volume), and the kernel
    answers ``stat`` of the mount root out of that attribute cache without
    asking the daemon anything — so a superblock that was aborted moments ago
    still stats **successfully**, and this function would call it usable and
    hand out a channel nothing can serve. ``statvfs`` is the cheapest
    operation that has to reach the daemon, so it is the cheapest one that
    tells the truth. Measured on an aborted mount (thanks to the
    agent_sessions probe, which found this the hard way): ``stat`` of the root
    and of a known file both succeed, while ``statvfs``, ``listdir``, ``open``
    and any write all return ``ENOTCONN``.
    """
    done = threading.Event()
    result = {"dead": False}

    def _probe() -> None:
        try:
            os.statvfs(mount_dir)
        except OSError as e:
            result["dead"] = e.errno in (errno.ENOTCONN, errno.EIO)
        finally:
            done.set()

    threading.Thread(target=_probe, name="uvol-main-probe", daemon=True).start()
    done.wait(timeout)
    return result["dead"]


def mark_main_dead(channel: str) -> None:
    """Record that ``channel``'s main premount was aborted, so acquire_channel
    goes straight to a runtime channel without probing."""
    with _claim_lock:
        _main_dead.add(channel)
        _main_claimed.add(channel)


def acquire_channel(channel: str) -> BrokerChannel:
    """Lease a channel for one mount: the main premount if still free and
    alive, otherwise a broker-created runtime channel."""
    with _claim_lock:
        main_free = channel not in _main_claimed and channel not in _main_dead
    if main_free:
        main_dir = os.path.join(channel, _MAIN_SUBPATH)
        if main_channel_dead(main_dir):
            # Aborted earlier in this pod's life (a dead daemon the broker
            # cleaned up). It stays dead until the pod goes; use a fresh one.
            _logger.warning(
                "[broker] main channel %s is an aborted FUSE superblock; leasing a runtime channel instead",
                main_dir,
            )
            mark_main_dead(channel)
        else:
            with _claim_lock:
                if channel not in _main_claimed:
                    _main_claimed.add(channel)
                    return BrokerChannel(
                        mount_dir=main_dir,
                        comm_sock=os.path.join(channel, "ctl", "jfs-comm.sock"),
                        subpath=_MAIN_SUBPATH,
                        is_main=True,
                    )
    sub = f"vol-{uuid.uuid4().hex[:8]}"
    comm_name = _request_mount(channel, sub)
    return BrokerChannel(
        mount_dir=os.path.join(channel, sub),
        comm_sock=os.path.join(channel, "ctl", comm_name),
        subpath=sub,
        is_main=False,
    )


def release_channel(channel: str, ch: BrokerChannel, *, served: bool = True) -> None:
    """Return a channel lease. Runtime channels are unmounted by the broker
    ('U'), so the next mount gets a fresh FUSE connection.

    The main channel is owned by the pod lifecycle (NodeUnpublish): the broker
    keeps its FUSE connection, so it can only be reused as the SAME
    superblock. Once a client has served a volume on it (``served``, the
    default), that superblock's kernel dentry and attribute caches describe
    that volume for up to the mount's entry/attr timeouts. A different volume
    adopting it would see them: creates of names the old volume had fail
    ENOENT, and ``stat`` finds the old volume's files that do not exist in the
    new one (reproduced on dogfood 2026-09-30). So a served main channel is
    aborted and never reused -- later mounts in the pod lease runtime
    channels -- and anything still touching its path gets ENOTCONN instead of
    blocking on an unserved mount. Only a main channel no client ever adopted
    (a mount that failed before starting one, ``served=False``) goes back to
    the pool."""
    if ch.is_main:
        if not served:
            with _claim_lock:
                _main_claimed.discard(channel)
            return
        _abort_channel(channel, ch)
        mark_main_dead(channel)
        return
    _unmount_channel(channel, ch)


def retire_channel(channel: str, ch: BrokerChannel) -> None:
    """Give up a channel without making it reusable.

    Called when the adopter's FUSE server could not be confirmed dead. A
    channel whose server is still running must never be handed to another
    mount: two juicefs clients on one FUSE connection interleave requests and
    corrupt each other's sessions (writes fail EBADF, the checkpoint verb
    reports "JuiceFS client was restarted"). Runtime channels are handed back
    to the broker — its 'U' verb aborts the FUSE connection and unmounts —
    while the main channel is left claimed, so this pod does one fewer
    concurrent mount rather than sharing a live session; NodeUnpublish
    reclaims it.

    In both cases the FUSE connection is **aborted**. The broker keeps a main
    channel's fd open by design (so a crashed client can be resumed), which
    means a client that died without a successor leaves a superblock nobody
    serves and nobody can abort from inside the pod: every request into it
    blocks in D state, uninterruptibly, and the supervisor's own probe of the
    mountpoint pins it too. On 2026-09-10 that froze a workspace's home volume
    for good — the only exit was deleting the pod. Aborting turns that into
    ENOTCONN for everyone waiting, which is recoverable. Data is not at risk:
    it is in the object store and the metadata index, not in the connection.
    """
    if ch.is_main:
        _logger.error(
            "[broker] retiring the main channel of %s: its client did not exit, so the channel "
            "cannot be reused by another mount in this pod; aborting its FUSE connection so "
            "waiters fail instead of hanging",
            channel,
        )
        _abort_channel(channel, ch)
        return
    _logger.error("[broker] retiring runtime channel %s: its client did not exit", ch.subpath)
    _unmount_channel(channel, ch)


def _abort_channel(channel: str, ch: BrokerChannel) -> None:
    """'A' verb: abort the channel's FUSE connection without unmounting it or
    changing the broker's mount accounting. Only the broker can do this — it
    is privileged and mounts fusectl in its own namespace; the pod has no
    /sys/fs/fuse/connections. A refusal (a broker that predates the verb, or
    one that could not reach fusectl) is logged as an error rather than
    hidden: it means the outcome is the old one — whatever is blocked on this
    mount stays blocked until the pod goes away."""
    try:
        with _control(channel) as sock:
            sock.sendall(b"A" + ch.subpath.encode())
            status = sock.recv(1)
        if not status or status[0] != _STATUS_OK:
            _logger.error(
                "[broker] abort of channel %s was refused: the broker could not abort its FUSE connection "
                "(predates the 'A' verb, or has no fusectl); anything blocked on this mount will stay blocked",
                ch.subpath,
            )
    except OSError as e:
        _logger.warning("[broker] abort of channel %s failed: %s", ch.subpath, e)


def query_health(channel: str, subpath: str = "") -> Optional[list]:
    """'H' verb: the broker's latest health sample for this volume's channels.

    Returns a list of ``{"channel", "known", "waiting", "stuck_seconds",
    "sessions"}`` dicts, or ``None`` when the broker predates the verb or the
    socket is unreachable. Read-only and answered from the broker's own
    sampler, so it is cheap to call and — unlike anything that touches the
    mount — cannot block on a wedged FUSE connection.
    """
    import json

    try:
        with _control(channel) as sock:
            sock.sendall(b"H" + subpath.encode())
            reply = b""
            while True:
                chunk = sock.recv(65536)
                if not chunk:
                    break
                reply += chunk
                if len(chunk) < 65536:
                    break
    except OSError as e:
        _logger.debug("[broker] health query on %s failed: %s", channel, e)
        return None
    if not reply or reply[0] != _STATUS_OK:
        return None
    try:
        parsed = json.loads(reply[1:].decode() or "[]")
    except ValueError:
        return None
    return parsed if isinstance(parsed, list) else None


def _unmount_channel(channel: str, ch: BrokerChannel) -> None:
    try:
        with _control(channel) as sock:
            sock.sendall(b"U" + ch.subpath.encode())
            status = sock.recv(1)
        if not status or status[0] != _STATUS_OK:
            _logger.warning("[broker] release of channel %s was refused", ch.subpath)
    except OSError as e:
        _logger.warning("[broker] release of channel %s failed: %s", ch.subpath, e)


def _control(channel: str) -> socket.socket:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(30.0)
    sock.connect(os.path.join(channel, "ctl", "broker.sock"))
    return sock


def _mounted_here(path: str) -> bool:
    """Is ``path`` a mountpoint in THIS process's mount namespace?

    Reads /proc/self/mountinfo rather than stat()ing the path: a premounted
    FUSE channel that no client is serving yet blocks every operation on it,
    so stat-based checks hang instead of answering.
    """
    try:
        with open("/proc/self/mountinfo") as f:
            for line in f:
                fields = line.split()
                if len(fields) > 4 and fields[4] == path:
                    return True
    except OSError:
        return False
    return False


def _request_mount(channel: str, subpath: str) -> str:
    """'M' verb: broker premounts a new channel at ``subpath`` and replies
    with the in-volume name of its jfs-comm socket."""
    try:
        with _control(channel) as sock:
            sock.sendall(b"M" + subpath.encode())
            reply = sock.recv(4096)
    except OSError as e:
        raise VolumeMountError(f"broker mount request for channel {subpath!r} failed: {e}") from e
    if not reply or reply[0] != _STATUS_OK or len(reply) < 2:
        raise VolumeMountError(
            f"broker refused to create channel {subpath!r} "
            f"(status={reply[0] if reply else 'no reply'}); see the broker's node logs"
        )
    comm_name = reply[1:].decode()
    # Confirm the premount reached THIS pod's mount namespace — from
    # /proc/self/mountinfo, never by touching the path.
    #
    # A premounted channel has no server until our juicefs client adopts it,
    # and any filesystem operation on it queues in the kernel until one
    # appears. The old check here was os.path.isdir(), which is exactly such
    # an operation: it blocked forever on a healthy premount, and the wait
    # ended only when something aborted the connection — then surfaced as the
    # thoroughly misleading "is missing" (a 5-minute hang on dogfood,
    # 2026-09-13, released by the broker's auto-abort). mountinfo answers the
    # real question (did the mount propagate here?) and cannot block.
    path = os.path.join(channel, subpath)
    if not _mounted_here(path):
        raise VolumeMountError(
            f"broker reported channel {subpath!r} mounted but {path} is not in this pod's "
            f"mount namespace; the premount did not propagate (see the broker's node logs)"
        )
    return comm_name


def symlink_requested_path(requested: str, actual: str) -> bool:
    """Expose the channel mount at the caller-requested path via symlink
    (an unprivileged pod cannot bind-mount). Returns True if a link was
    made; False if ``requested`` already IS the actual path."""
    req, act = Path(requested), Path(actual)
    if req == act:
        return False
    if req.is_symlink():
        old = os.readlink(req)
        if old == str(act):
            return False
        # A symlink into the same broker channel volume is OURS — left by an
        # earlier mount in this pod that died before cleanup, or a task retry
        # that leased a different runtime channel. Refusing here would
        # permanently break same-pod retries: a retry can lease a fresh
        # channel, so the old link never matches the new target. Anything
        # pointing elsewhere is the caller's and must not be clobbered, even
        # when it looks dangling: ownership is decided from the link alone,
        # because stat()ing a target whose FUSE client is gone hangs (see
        # _mounted_here), and a target we cannot stat is not proof it is
        # stale. A relative target is relative to the link, not to our cwd.
        # Leading ../ components are safe after resolving req.parent. A ..
        # after a named component could cross a symlink in the old target;
        # neither collapse it lexically nor stat into a possibly dead mount.
        named_component = False
        for part in Path(old).parts:
            if part == ".." and named_component:
                raise VolumeMountError(
                    f"cannot expose volume at {requested}: symlink to {old} has ambiguous parent traversal"
                )
            if part not in {"..", ".", Path(old).anchor}:
                named_component = True
        target = os.path.join(os.path.realpath(req.parent), old)
        # Absolute links can retain the channel's lexical spelling (e.g.
        # macOS /tmp -> /private/tmp). Recognize both spellings without
        # resolving an arbitrary old target inside an unserved filesystem.
        channel_parents = {act.parent, Path(os.path.realpath(act.parent))}
        if Path(os.path.normpath(target)).parent in channel_parents:
            _logger.warning(
                "[broker] replacing stale channel symlink %s -> %s (new channel %s)", requested, old, actual
            )
            req.unlink()
        else:
            raise VolumeMountError(f"cannot expose volume at {requested}: it is a symlink to {old}, not {actual}")
    if req.exists():
        # mount() pre-creates the mountpoint directory (for the non-broker
        # path); in broker mode we replace that empty dir with the symlink.
        # Anything non-empty is the caller's data and must not be clobbered.
        if req.is_dir() and not any(req.iterdir()):
            req.rmdir()
        else:
            raise VolumeMountError(f"cannot expose volume at {requested}: path exists and is not an empty directory")
    req.parent.mkdir(parents=True, exist_ok=True)
    req.symlink_to(act)
    return True


# ---- block mode --------------------------------------------------------------
#
# A block-mode Volume holds one ext4 image file. The broker attaches it as a
# loop device and mounts ext4 at a subpath of the channel volume, so small-file
# workloads get in-kernel metadata instead of a FUSE round trip per operation.
# The broker only allows it for pods matching its ``blockAllow`` rules (namespace, service account, or both)
# (attaching makes the node kernel parse tenant-controlled filesystem bytes),
# so every call here can be refused with a reason; callers surface it.

_BLOCK_FORMAT = b"F"
_BLOCK_ATTACH = b"L"
_BLOCK_FREEZE = b"Z"
_BLOCK_GROW = b"G"
_BLOCK_TRIM = b"T"
_BLOCK_DETACH = b"X"


def _block_verb(channel: str, verb: bytes, *fields: str, timeout: float = 30.0) -> str:
    """Send one block verb (NUL-separated fields); raise with the broker's reason on refusal.

    Returns whatever the broker appended to its OK status (e.g. freeze state)."""
    try:
        with _control(channel) as sock:
            sock.settimeout(timeout)
            sock.sendall(verb + "\x00".join(fields).encode())
            reply = sock.recv(4096)
    except OSError as e:
        raise VolumeMountError(f"broker block request {verb.decode()!r} failed: {e}") from e
    if not reply or reply[0] != _STATUS_OK:
        reason = reply[1:].decode(errors="replace") if len(reply) > 1 else "no reason given"
        raise VolumeMountError(f"broker refused block request {verb.decode()!r}: {reason}")
    return reply[1:].decode(errors="replace")


def block_image_ref(channel: str, image_path: str) -> str:
    """The image path as the broker wants it: relative to the channel volume,
    inside one of its FUSE channels (e.g. ``mnt/bk.img``)."""
    # Resolve both sides: a symlinked channel dir (or /tmp -> /private/tmp on
    # macOS) must not make a path inside the channel look like it is outside.
    rel = os.path.relpath(os.path.realpath(image_path), os.path.realpath(channel))
    if rel.startswith(".."):
        raise VolumeMountError(f"block image {image_path} is not inside the channel volume {channel}")
    return rel


def block_format(channel: str, image_path: str) -> None:
    """mkfs.ext4 the (already sized) image. Runs broker-side: task images need no e2fsprogs."""
    _block_verb(channel, _BLOCK_FORMAT, block_image_ref(channel, image_path), timeout=300.0)


def block_attach(channel: str, image_path: str, subpath: str) -> str:
    """Loop-attach the image and mount it at ``<channel>/<subpath>``; returns that path."""
    _block_verb(channel, _BLOCK_ATTACH, block_image_ref(channel, image_path), subpath, timeout=120.0)
    path = os.path.join(channel, subpath)
    if not _mounted_here(path):
        raise VolumeMountError(
            f"broker attached block image at {subpath!r} but {path} is not in this pod's mount "
            f"namespace; the mount did not propagate (see the broker's node logs)"
        )
    return path


def block_freeze(channel: str, subpath: str, frozen: bool) -> dict:
    """Freeze (or thaw) the ext4 mount around a Volume commit.

    The broker numbers freezes and thaws a freeze itself after a bound; a thaw
    reply says whether that happened to this generation first. Returns the
    parsed reply, e.g. ``{"gen": "3", "autothawed": "1"}`` (empty from an older
    broker that replies with a bare status)."""
    reply = _block_verb(channel, _BLOCK_FREEZE, "1" if frozen else "0", subpath, timeout=120.0)
    return dict(kv.split("=", 1) for kv in reply.split() if "=" in kv)


def block_grow(channel: str, subpath: str) -> None:
    """Online-resize ext4 to the image file's current size (extend the file first)."""
    _block_verb(channel, _BLOCK_GROW, subpath, timeout=120.0)


def block_trim(channel: str, subpath: str) -> None:
    """Discard freed ext4 blocks so their space is released from the Volume."""
    _block_verb(channel, _BLOCK_TRIM, subpath, timeout=300.0)


def block_detach(channel: str, subpath: str) -> None:
    """Thaw and unmount; the loop device is released automatically."""
    _block_verb(channel, _BLOCK_DETACH, subpath, timeout=120.0)
