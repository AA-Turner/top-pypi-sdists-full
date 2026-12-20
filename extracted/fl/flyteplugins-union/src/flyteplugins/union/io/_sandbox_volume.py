"""Committed sandbox disks (:class:`SandboxVolume`) and memory snapshots (:class:`SandboxSnapshot`)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from flyteplugins.union.io._ro_volume import ROVolume


class SandboxVolume(ROVolume):
    """An immutable sandbox disk committed with ``sb.commit()`` or ``sb.close(commit=True)``.

    Pass a ``SandboxVolume`` as ``disk=`` to ``env.session(name, disk=vol)`` or
    ``env.connect(name, disk=vol)``, or as ``SandboxEnvironment(base_disk=vol)``.
    Each new sandbox starts on its own private copy; the source volume is
    unchanged. A committed disk can only start sandboxes on the cluster that
    committed it.

    Pass it between tasks typed as ``SandboxVolume`` (not ``ROVolume``) so it
    can be used to start new sandboxes in downstream tasks.
    """

    # Internal metadata populated when the disk is committed.
    base: str = ""
    signature: str = ""
    #: Unused.
    expires_at: Optional[datetime] = None

    @classmethod
    async def from_artifact(
        cls,
        name: str,
        version: str = "latest",
        *,
        project: Optional[str] = None,
        domain: Optional[str] = None,
    ) -> "SandboxVolume":
        """Load a sandbox disk published as artifact ``name`` (via ``publish_on_exit`` or ``env.connect``).

        Defaults to the latest version and the project and domain Flyte was
        initialized with. Pass the returned volume to
        ``env.session(name, disk=...)``, ``env.connect(name, disk=...)``, or
        ``SandboxEnvironment(base_disk=...)`` on the cluster that committed it.

        Raises :class:`~flyteplugins.union.errors.SandboxUsageError` if the
        artifact is not a committed sandbox disk.
        """
        from flyte.remote import Artifact

        from flyteplugins.union.errors import SandboxUsageError

        artifact = await Artifact.get.aio(name, version=version, project=project, domain=domain)
        value = await artifact.to_python.aio(cls)
        if not isinstance(value, SandboxVolume) or not value.base or not value.signature:
            raise SandboxUsageError(
                f"artifact {name} version {artifact.version} is not a sandbox session's disk (it names no base "
                f"image or is signed by no node): publish one with SandboxEnvironment(publish_on_exit=...)"
            )
        return value

    async def clone(self, destination: str, name: Optional[str] = None, **kwargs: Any) -> "SandboxVolume":
        """Not supported; always raises :class:`~flyteplugins.union.errors.SandboxUsageError`.

        A sandbox can only start on a disk committed by its cluster. To create
        a new copy, start a sandbox with ``disk=vol`` and commit it instead.
        """
        from flyteplugins.union.errors import SandboxUsageError

        raise SandboxUsageError(
            f"SandboxVolume {self.name} can't be cloned: a sandbox starts only on a disk its cluster committed. "
            f"Start a sandbox on it (disk=...) and commit that instead"
        )


class SandboxSnapshot(SandboxVolume):
    """A sandbox's disk, memory, running processes, and mounts captured with ``sb.snapshot()`` or ``sb.suspend()``.

    Pass it to ``env.session(name, snapshot=snap)`` or
    ``env.connect(name, snapshot=snap)`` to restore disk, memory, and processes.
    Because ``SandboxSnapshot`` subclasses :class:`SandboxVolume`, passing it as
    ``disk=snap`` starts a new sandbox from its disk alone.
    """

    # Internal compatibility identifier required when restoring memory state.
    compat_key: str = ""
    #: Number of vCPUs the snapshot was captured with.
    vcpus: int = 0
    #: Memory size in MiB the snapshot was captured with.
    mem_mib: int = 0
    #: Snapshot generation number.
    generation: int = 0
    #: Name of the sandbox this snapshot was taken from.
    origin_session: str = ""
