"""Runtime errors raised by flyteplugins-union (volumes, sandbox sessions, forks).

These subclass the :mod:`flyte.errors` taxonomy, so they keep flyte's
system/user recoverability classification (and their ``str()`` is the
message), while giving callers a stable ``flyteplugins.union.errors`` surface
to catch — e.g. ``except VolumeMountError`` or, more broadly, ``except
VolumeError`` (system) / ``except VolumeUsageError`` (caller misuse).

Each concrete type carries a fixed error ``code`` (surfaced on the flyte error
envelope) via the ``_code`` class attribute; subclasses just override it.
"""

from __future__ import annotations

from flyte.errors import RuntimeSystemError, RuntimeUserError


class VolumeError(RuntimeSystemError):
    """Base for Volume *system* failures — infra/runtime problems the caller
    didn't cause (mount client died, command failed, …). A ``flyte.errors``
    *system* error."""

    #: Stable error code surfaced on the flyte error envelope.
    _code = "VolumeError"

    def __init__(self, message: str) -> None:
        super().__init__(self._code, message)


class VolumeMountError(VolumeError):
    """The volume could not be mounted — the client exited prematurely, the
    metadata store failed to start, or format failed."""

    _code = "VolumeMountFailed"


class VolumeMountTimeout(VolumeMountError):
    """The mount did not become a FUSE mountpoint within the timeout. A kind of
    :class:`VolumeMountError`, so ``except VolumeMountError`` catches it too."""

    _code = "VolumeMountTimeout"


class VolumeCommandError(VolumeError):
    """A backend CLI invocation (e.g. ``juicefs``) exited non-zero."""

    _code = "VolumeCommandFailed"


class VolumeUnmountError(VolumeError):
    """The volume could not be unmounted (``fusermount`` kept returning EBUSY)."""

    _code = "VolumeUnmountFailed"


class VolumeUnmountUnsupportedError(VolumeUnmountError):
    """The runtime cannot unmount the FUSE client at all because ``fusermount``
    can't reach its mount table (``/etc/mtab`` is missing, read-only, or
    unwritable). Unlike a transient :class:`VolumeUnmountError` (EBUSY), retrying
    won't help — the image is missing the ``/etc/mtab`` → ``/proc/self/mounts``
    symlink most base images carry. The terminal seal treats this as recoverable:
    it falls back to a keep-alive (live) commit, leaving the mount in place. A
    kind of :class:`VolumeUnmountError`, so ``except VolumeUnmountError`` catches
    it too."""

    _code = "VolumeUnmountUnsupported"


class VolumeCommitError(VolumeError):
    """A keep-alive checkpoint could not be made durable: the writeback staging
    queue did not finish uploading to object storage (it timed out, or its
    progress couldn't be observed because the mount was wedged/gone), so
    publishing the snapshot would seal a metadata index that references chunks
    not yet in object storage. A later hard-kill would then lose those chunks,
    leaving dangling references that read as EIO. The live mount is intact and
    its data is not lost — retry the checkpoint once uploads catch up."""

    _code = "VolumeCommitFailed"


class VolumeUsageError(RuntimeUserError):
    """Base for Volume *user* errors — caller misuse the caller can fix. A
    ``flyte.errors`` *user* error."""

    _code = "VolumeUsageError"

    def __init__(self, message: str) -> None:
        super().__init__(self._code, message)


class VolumeStoreTypeNotSet(VolumeUsageError):
    """The Volume's ``metadata_store_type`` is unset and couldn't be resolved."""

    _code = "VolumeStoreTypeNotSet"


class VolumeNotForkable(VolumeUsageError):
    """Fork was requested on a Volume that is neither mounted nor has an index."""

    _code = "VolumeNotForkable"


class VolumeNotMounted(VolumeUsageError):
    """An operation that needs a live mount was called on an unmounted Volume."""

    _code = "VolumeNotMounted"


class VolumeMigrateNoop(VolumeUsageError):
    """Metadata-store migration was requested to the store type already in use."""

    _code = "VolumeMigrateNoop"


class VolumeNoIndex(VolumeUsageError):
    """An operation needs a published index, but the Volume has none."""

    _code = "VolumeNoIndex"


class SandboxSessionError(RuntimeUserError):
    """A sandbox session could not be started, or ended before it was ready.
    A ``flyte.errors`` *user* error: the task that started the session fails
    as its own, and isn't retried as a system failure would be."""

    _code = "SandboxSessionError"

    def __init__(self, message: str) -> None:
        super().__init__(self._code, message)


class SandboxSessionEnded(SandboxSessionError):
    """A call into a sandbox failed because its session has ended: its
    microVM was lost (e.g. its node restarted), it ran past its maximum
    duration, or it was aborted. The message says which. A kind of
    :class:`SandboxSessionError`."""

    _code = "SandboxSessionEnded"


class SandboxNotFound(SandboxSessionError):
    """There is no sandbox of that name, and the call (``create=False``)
    makes none. A kind of :class:`SandboxSessionError`."""

    _code = "SandboxNotFound"


class SandboxNotSupported(SandboxSessionError):
    """The platform's SandboxService does not offer this yet: restoring a
    sandbox whose run has ended (``ResumeSandbox``), or listing a sandbox's
    runs (``ListSandboxRuns``). Raised rather than guessed at, so a caller
    can tell "not yet" from a failure. A kind of :class:`SandboxSessionError`."""

    _code = "SandboxNotSupported"


class SandboxUsageError(RuntimeUserError):
    """A sandbox session was used in a way that can't work: started outside a
    task, with a flyte that has no sessions, or used after its ``async with``
    block ended. A ``flyte.errors`` *user* error."""

    _code = "SandboxUsageError"

    def __init__(self, message: str) -> None:
        super().__init__(self._code, message)


class SandboxCommandFailed(RuntimeUserError):
    """A command run with ``sb.run(...)`` exited with a nonzero code (``check``
    is on by default). ``.result`` is its :class:`~flyteplugins.union.sandbox.CommandResult`:
    the exit code, stdout and stderr. A ``flyte.errors`` *user* error."""

    _code = "SandboxCommandFailed"

    def __init__(self, message: str, result: object) -> None:
        super().__init__(self._code, message)
        self.result = result

    def __reduce__(self):
        # `args` holds only the message: rebuilt with its result too.
        return (type(self), (str(self), self.result))


class SandboxCommandTimedOut(SandboxCommandFailed):
    """A command ran past its ``timeout`` and was stopped. A kind of
    :class:`SandboxCommandFailed`."""

    _code = "SandboxCommandTimedOut"


class VolumeCloneUnsupported(VolumeUsageError):
    """:meth:`Volume.clone` can't copy to the requested destination server-side
    (a different storage backend, two GCS buckets or Azure containers, or two S3
    buckets without boto3 installed), or the destination is the source itself."""

    _code = "VolumeCloneUnsupported"


class ForkError(RuntimeUserError):
    """Base for :func:`~flyteplugins.union.fork` *user* errors: the fork could not
    be planned or submitted as asked. A ``flyte.errors`` *user* error."""

    _code = "ForkError"

    def __init__(self, message: str) -> None:
        super().__init__(self._code, message)


class SourceActionNotStartedError(ForkError, ValueError):
    """An action named by the fork (an input override, ``target_action`` or
    ``wait_for``) does not exist in the source run *yet*: the source is still
    running and has not reached it. Only actions the source has reached can be
    overridden or waited for. Also a ``ValueError``, like the "does not exist"
    error a finished source raises."""

    _code = "SourceActionNotStarted"

    def __init__(self, message: str, action: str = "", run: str = "") -> None:
        super().__init__(message)
        self.action = action
        self.run = run

    def __reduce__(self):
        return (type(self), (str(self), self.action, self.run))


class ForkWaitTimeoutError(ForkError):
    """``wait_timeout`` elapsed before every ``wait_for`` action finished in the
    source run. ``.pending`` lists the actions still unfinished. Nothing was
    forked."""

    _code = "ForkWaitTimeout"

    def __init__(self, pending: list[str], run: str = "", timeout: object = None) -> None:
        self.pending = list(pending)
        self.run = run
        self.timeout = timeout
        after = f" after {timeout}" if timeout is not None else ""
        super().__init__(
            f"Timed out{after} waiting for {', '.join(self.pending)} to succeed in run {run or '?'}; "
            f"nothing was forked."
        )

    def __reduce__(self):
        return (type(self), (self.pending, self.run, self.timeout))


class ForkWaitFailedError(ForkError):
    """A ``wait_for`` action ended in the source run without succeeding
    (failed, aborted or timed out), so it has no output for the fork to reuse.
    ``.action`` and ``.phase`` say which and how. Nothing was forked."""

    _code = "ForkWaitFailed"

    def __init__(self, action: str, phase: object, run: str = "") -> None:
        self.action = action
        self.phase = phase
        self.run = run
        shown = getattr(phase, "value", phase)
        super().__init__(
            f"Action {action!r} ended {str(shown).upper()} in run {run or '?'} instead of succeeding, so there is "
            f"no output to reuse; nothing was forked. Fork without waiting for it to re-run it in the fork."
        )

    def __reduce__(self):
        return (type(self), (self.action, self.phase, self.run))
