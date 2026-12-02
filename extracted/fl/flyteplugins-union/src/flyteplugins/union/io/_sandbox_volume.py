"""A sandbox session's disk, committed: the volume a session starts on a copy of."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from flyteplugins.union.io._ro_volume import ROVolume


class SandboxVolume(ROVolume):
    """A sandbox session's disk at a commit (``sb.commit()``, ``sb.close(commit=True)``).

    It is immutable: every session started on it (``env.session(name, volume=v)``)
    gets a copy of its own, and ``v`` is unchanged. Pass it between tasks as an
    input or output like any volume, typed as ``SandboxVolume``: through a
    ``ROVolume``-typed input, its base and signature are dropped, and no
    session starts on it. It holds one file, ``volume.img``: the session's
    changes over its base image, as an ext4 overlay upper.
    """

    #: The base image id the disk was made on. A session starts only on a disk
    #: of its node's base.
    base: str = ""
    #: The committing node's signature over the disk and its base: a node starts a session only on a
    #: disk signed by its cluster, so a SandboxVolume's fields can't be changed by hand.
    signature: str = ""
    #: Reserved: when it may be deleted. Nothing sets or enforces it today.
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
        """The disk a session published as artifact ``name``
        (``SandboxEnvironment(publish_on_exit=...)``): its latest version, or
        ``version``. ``env.session(name, volume=...)`` starts a session on a copy of
        it, on the cluster that committed it. ``project`` and ``domain``
        default to the ones flyte is initialised with.

        Fails with ``SandboxUsageError`` if the artifact is not a session's
        disk."""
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
        """A copy of it in ``destination`` (see ``Volume.clone``), with its
        base. No node signed the copy, which is stored elsewhere, so no session
        starts on it: a session's disk is one its cluster committed."""
        copy = await super().clone(destination, name, **kwargs)
        update: dict[str, Any] = {"base": self.base, "signature": "", "expires_at": None}
        return copy.model_copy(update=update) if isinstance(copy, SandboxVolume) else copy


class SandboxSnapshot(SandboxVolume):
    """A sandbox session's disk, memory and processes at one instant
    (``sb.snapshot()``, ``sb.suspend()``).

    It is a :class:`SandboxVolume` whose volume also holds the VM's memory and
    device state beside its disk image, so ``env.session(name, volume=s)`` starts a
    session on a copy of its disk alone, as any SandboxVolume. A session
    suspended with ``sb.suspend()`` resumes where it was paused with
    ``env.session(name, snapshot=s)``.
    """

    #: What a VM restored from it must match: the node's Firecracker, kernel,
    #: drives, boot arguments, CPU, and the VM's size.
    compat_key: str = ""
    vcpus: int = 0
    mem_mib: int = 0
    #: Counts the snapshots of its volume's lineage.
    generation: int = 0
    #: The session it was taken of.
    origin_session: str = ""
