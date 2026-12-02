"""Turning what the user typed into a Volume, the same way for every command.

A Volume is named one of two ways:

* a **locator**, the object-store path of a published version's metadata.
  Reading it needs object-store credentials and nothing else, so a laptop can
  use a volume without reaching the control plane at all;
* a **run handle**, ``RUN/ACTION[:OP]``, resolved through the control plane
  from that action's outputs (then inputs).

``flyte mount volume`` names one with a flag -- exactly one of ``--artifact``,
``--run``/``--action`` or ``--locator`` -- leaving ``MOUNTPOINT`` as its only
positional (see :class:`VolumeRef`, which is where that choice is explained).
``flyte explore volume`` still takes ``RUN [ACTION]`` positionals, or a
locator. Both end up here, so they resolve, authenticate and check
object-store access identically.
"""

from __future__ import annotations

import dataclasses
from typing import TYPE_CHECKING, Any, Optional

import rich_click as click

from flyteplugins.union._cloud_env import GCS_SCHEMES, S3_SCHEME
from flyteplugins.union.cli._object_store import ensure_access, friendly_errors, volume_uri

if TYPE_CHECKING:
    from flyteplugins.union.remote import VolumeExplore

# Every scheme a Volume's metadata can live under.
LOCATOR_SCHEMES = (S3_SCHEME, *GCS_SCHEMES, "abfs://", "abfss://", "oss://", "cos://", "file://")

# The entrypoint task's action, and so where a run's Volume usually is.
ROOT_ACTION = "a0"


def is_locator(ref: str) -> bool:
    return ref.startswith(LOCATOR_SCHEMES)


@dataclasses.dataclass(frozen=True)
class VolumeRef:
    """How a Volume was named: exactly one of ``locator`` / ``run_name`` /
    ``artifact_name`` is set.

    Three ways, and they are not interchangeable:

    * a **locator** is one immutable version, readable with object-store
      credentials and nothing else;
    * a **run handle** is one action's output, which is provenance;
    * an **artifact** is a moving name, and the only one of the three a human
      would choose to type twice -- or that ``--latest`` can resolve against,
      which is why ``version`` only means anything beside it.
    """

    locator: Optional[str] = None
    run_name: Optional[str] = None
    action_name: str = ROOT_ACTION
    op_name: Optional[str] = None
    artifact_name: Optional[str] = None
    # Which version of the artifact. ``None`` means its latest. Meaningless for
    # the other two forms, which each already name exactly one version.
    version: Optional[str] = None

    @classmethod
    def parse(cls, ref: str) -> VolumeRef:
        """A locator, or ``RUN/ACTION[:OP]``; anything else is a usage error.

        A bare run name is refused rather than guessed: in one positional it is
        indistinguishable from a typo.
        """
        if is_locator(ref):
            return cls(locator=ref)
        handle, _, op_name = ref.partition(":")
        parts = handle.split("/")
        if len(parts) != 2 or not all(parts):
            raise click.UsageError(
                f"cannot read {ref!r} as a volume reference. Give either a locator "
                f"({LOCATOR_SCHEMES[0]}...), or RUN/ACTION, optionally RUN/ACTION:OP."
            )
        return cls(run_name=parts[0], action_name=parts[1], op_name=op_name or None)

    @classmethod
    def from_args(cls, run_or_locator: str, action_name: Optional[str], op_name: Optional[str]) -> VolumeRef:
        """``RUN [ACTION] [--op-name OP]`` as separate arguments, or a locator in RUN's place."""
        if is_locator(run_or_locator):
            if action_name or op_name:
                raise click.UsageError("A locator names one version already; ACTION and --op-name do not apply.")
            return cls(locator=run_or_locator)
        return cls(run_name=run_or_locator, action_name=action_name or ROOT_ACTION, op_name=op_name)

    @classmethod
    def from_flags(
        cls,
        *,
        artifact_name: Optional[str] = None,
        run_name: Optional[str] = None,
        action_name: Optional[str] = None,
        op_name: Optional[str] = None,
        locator: Optional[str] = None,
        version: Optional[str] = None,
    ) -> VolumeRef:
        """One flag per way of naming a volume, rather than a positional guessed
        by shape.

        A bare string is a guess, and the artifact case had no syntax at all --
        :meth:`parse` accepts a locator or exactly ``RUN/ACTION``, so an
        artifact name was simply an error. Separate flags also leave the mount
        point as a command's only positional, which removes the ordering trap
        two optional positionals in front of a required one creates: click fills
        them left to right and reports the wrong error.
        """
        given = [
            name
            for name, value in (("--artifact", artifact_name), ("--run", run_name), ("--locator", locator))
            if value
        ]
        if len(given) > 1:
            raise click.UsageError(f"give exactly one of --artifact / --run / --locator, not {' and '.join(given)}.")
        # Checked before "nothing given", so that `--action a0` on its own gets
        # the error naming what is missing: --action is not one of the three
        # ways, so it leaves `given` empty and would fall through to the generic
        # message.
        if run_name and not action_name:
            raise click.UsageError("--run needs --action: a run publishes a volume per action.")
        if action_name and not run_name:
            raise click.UsageError("--action needs --run.")
        if not given:
            raise click.UsageError(
                "say which volume: --artifact NAME, or --run NAME --action NAME [--op-name NAME], or --locator s3://…"
            )
        if version and not artifact_name:
            raise click.UsageError(
                f"--latest/--version only mean something with --artifact; {given[0]} already names one version."
            )
        if locator:
            return cls(locator=locator)
        if artifact_name:
            return cls(artifact_name=artifact_name, version=version)
        return cls(run_name=run_name, action_name=action_name or ROOT_ACTION, op_name=op_name)

    @property
    def needs_control_plane(self) -> bool:
        return self.locator is None

    def __str__(self) -> str:
        if self.locator:
            return self.locator
        if self.artifact_name:
            return f"{self.artifact_name}@{self.version or 'latest'}"
        op = f":{self.op_name}" if self.op_name else ""
        return f"{self.run_name}/{self.action_name}{op}"

    def connect(self, cfg: Any, *, project: Optional[str] = None, domain: Optional[str] = None) -> None:
        """Initialize the control-plane client, which only a run handle needs.

        ``None`` for project/domain falls through to the CLI config; an empty
        string would override it and be rejected by the run service.
        """
        if self.needs_control_plane:
            cfg.init(project=project, domain=domain)

    async def resolve(self, *, region: Optional[str] = None) -> VolumeExplore:
        """Load the Volume, with object-store access prepared for what comes next.

        A locator is itself an object-store read, so access is checked before
        it; a run handle's first object-store read comes after, so access is
        checked once the Volume says where it lives. Either way the caller can
        read the Volume's bucket straight away.
        """
        from flyteplugins.union.remote import VolumeExplore

        if self.locator:
            from flyteplugins.union.io import Volume

            with friendly_errors(self.locator):
                ensure_access(self.locator, region=region)
                ve = VolumeExplore(await Volume.from_locator(self.locator))
        elif self.artifact_name:
            ve = VolumeExplore(await self._volume_from_artifact())
        else:
            ve = await VolumeExplore.from_action(
                run_name=self.run_name, action_name=self.action_name, op_name=self.op_name
            )
        # The volume records its own region, which beats a guess from the bucket.
        ensure_access(volume_uri(ve.volume), region=region or getattr(ve.volume, "region", None))
        return ve

    async def _volume_from_artifact(self):
        """The Volume an artifact names, at ``version`` or its latest.

        Asks the type engine for :class:`ROVolume` rather than ``Volume``: the
        stored literal is a published, immutable version, and the base class has
        no ``finalize`` -- so a handle typed as ``Volume`` mounts perfectly well
        and then fails to seal at the end of the session, which is a long way
        from the cause.
        """
        from flyte.remote import Artifact

        from flyteplugins.union.io._ro_volume import ROVolume

        wanted = self.version or "latest"
        try:
            artifact = Artifact.get(self.artifact_name, wanted)
        except Exception as e:
            raise click.ClickException(
                f"could not find artifact {self.artifact_name!r} at version {wanted!r}: {e}\n"
                f"`flyte get artifact {self.artifact_name}` lists what the registry has."
            ) from e
        vol = await artifact.to_python(ROVolume)
        if not hasattr(vol, "index"):
            raise click.ClickException(
                f"artifact {self.artifact_name!r} is not a Volume (it materialized as "
                f"{type(vol).__name__}). Only a Volume can be mounted."
            )
        return vol


def volume_ref_options(fn: Any) -> Any:
    """The options every command that resolves a :class:`VolumeRef` takes."""
    options = (
        click.option(
            "--project",
            help="Project to resolve RUN/ACTION in. Defaults to the CLI config; unused for a locator.",
        ),
        click.option(
            "--domain",
            help="Domain to resolve RUN/ACTION in. Defaults to the CLI config; unused for a locator.",
        ),
        click.option(
            "--region",
            help="Object-store region. Discovered from the bucket when omitted, so you should not normally need this.",
        ),
    )
    for option in reversed(options):
        fn = option(fn)
    return fn
