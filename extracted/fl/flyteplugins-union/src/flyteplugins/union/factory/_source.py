"""``factory.source(name)``: an artifact made outside the factory, resolved from the registry."""

from __future__ import annotations

from typing import Any, Mapping, Optional

from flyteplugins.union.factory._granularity import DimensionType
from flyteplugins.union.factory._internal.handle import ARTIFACT_KINDS, ArtifactHandle, ArtifactKind, _check_dims


def source(
    name: str,
    *,
    project: Optional[str] = None,
    domain: Optional[str] = None,
    type: Any = None,
    partitions: Optional[Mapping[str, DimensionType]] = None,
    kind: Optional[ArtifactKind] = None,
    description: str = "",
) -> ArtifactHandle:
    """An artifact made outside this factory. The factory resolves it from the registry.

    ``type`` and ``partitions`` may be left out: at deploy they are read from the registry,
    which fixed the partition keys with the artifact's first version (or a declaration).
    When ``partitions`` is given and the registry already has a schema for the name, the two
    must agree; when it has none, deploy declares it.

    Args:
        name: Artifact name in the registry.
        project, domain: Scope; defaults to the factory's own scope when omitted.
        type: The value type the artifact holds (``flyte.io.File``, ``Dir``, or ``DataFrame``).
        partitions: Dimension name to ``str``, ``int``, ``factory.Daily``, ``factory.Hourly``,
            ``factory.Weekly``, or ``factory.Monthly``.
        kind: Optional artifact kind (``model``, ``data``, ``generic``).
    """
    if kind is not None and kind not in ARTIFACT_KINDS:
        raise ValueError(f"source({name!r}, kind={kind!r}): an artifact kind is one of {list(ARTIFACT_KINDS)}")
    return ArtifactHandle(
        name=name,
        project=project,
        domain=domain,
        type=type,
        partitions=_check_dims(partitions or {}),
        source=True,
        kind=kind,
        description=description,
        registry=partitions is None,
    )
