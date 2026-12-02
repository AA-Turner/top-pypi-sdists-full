"""Reading the artifact registry: sources, existing partitions, and what a build published.

This module only reads. The factory never writes to the registry: a build's outputs are declared
as artifacts before its task is called (`flyte.artifacts.produces`) and the platform publishes them
from the action's outputs, recording that action as the source.

Registry calls a materialization makes, per node rather than per partition:

- `existing_by_range`: one `ListArtifacts` with the time range, the string values, and
  `latest_per_partition` for every partition of a node the plan touches.
- `observed_values`: `GetArtifactSchema` + `ListPartitionValues` when the planner enumerates `all(dim)`.
- `published`: after each build call, the version it declared.
- `source_schema`: at the start of a run, each source's current schema, to catch a change since deploy.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Mapping, Optional, Set

from flyteplugins.union.factory._granularity import _Granularity
from flyteplugins.union.factory._internal.handle import ArtifactHandle
from flyteplugins.union.factory._internal.partitions import (
    format_value,
    from_sdk_partitions,
    partition_key,
    product,
    to_sdk_partitions,
)

logger = logging.getLogger("flyte.factory")

#: How long to wait for a build's artifact to appear in the registry. It is published when the
#: platform handles the action's success, which normally takes well under a second.
PUBLISH_TIMEOUT_S = 120.0


def _is_not_found(e: BaseException) -> bool:
    """A NOT_FOUND status from the registry (grpc or connect), or the SDK's ``Artifact.get``
    ValueError for a partition with no version. Any other error propagates."""
    code = getattr(e, "code", None)
    try:
        name = code().name if callable(code) else getattr(code, "name", None)
    except Exception:
        name = None
    if isinstance(name, str) and name.upper() in ("NOT_FOUND", "NOTFOUND"):
        return True
    return isinstance(e, ValueError) and str(e).startswith("No version of artifact")


def version_key(handle: ArtifactHandle, artifact: Any) -> Optional[str]:
    """The partition key of a version for ``handle``'s dimensions; None when its keys differ from them.

    The registry stores a version whose keys disagree with the artifact's schema as published, so a
    version can lack a dimension or carry one the schema does not have. Either way it belongs to
    no partition of ``handle`` and is never read or pinned.
    """
    if schema_mismatch(handle, artifact):
        return None
    return partition_key(from_sdk_partitions(handle, artifact.partitions), handle.dims)


def schema_mismatch(handle: ArtifactHandle, artifact: Any) -> Optional[str]:
    """Why a version's partition keys differ from ``handle``'s dimensions, or None when they match."""
    keys = set(artifact.partitions or {})
    if keys == set(handle.dims):
        return None
    has = f"partitions [{', '.join(sorted(keys))}]" if keys else "no partitions"
    want = f"partitioned by [{', '.join(handle.dims)}]" if handle.dims else "unpartitioned"
    return f"version {artifact.version} has {has}; {handle.name} is {want}"


async def find_latest(handle: ArtifactHandle, values: Mapping[str, str], *, project: str, domain: str):
    """Latest addressable version for one partition, or None."""
    from flyte.remote import Artifact

    if not handle.dims:
        return await _latest_unpartitioned(handle, project=project, domain=domain)
    try:
        a = await Artifact.get.aio(
            handle.name, project=project, domain=domain, partitions=to_sdk_partitions(handle, values)
        )
    except Exception as e:
        if _is_not_found(e):
            return None
        raise
    return a


async def _latest_unpartitioned(handle: ArtifactHandle, *, project: str, domain: str):
    """The newest version of an unpartitioned artifact that carries no partition keys, or None.

    ``Artifact.get`` returns the newest version overall, which may be one published with keys the
    schema does not have. Listing newest first and skipping those keeps "latest" to versions the
    factory can actually read.
    """
    from flyte.remote import Artifact

    try:
        async for a in Artifact.listall.aio(handle.name, project=project, domain=domain):
            if not schema_mismatch(handle, a):
                return a
    except Exception as e:
        if not _is_not_found(e):
            raise
    return None


async def source_schema(handle: ArtifactHandle, *, project: str, domain: str):
    """The registry's current ``PartitionSchema`` for ``handle``'s name, or None when it has none."""
    from flyte.remote import Artifact

    try:
        return await Artifact.get_schema.aio(handle.name, project=project, domain=domain)
    except Exception as e:
        if _is_not_found(e):
            return None
        raise


async def pinned_version(handle: ArtifactHandle, version: str, *, project: str, domain: str):
    """One exact version of ``handle``, or None when the registry has no such version."""
    from flyte.remote import Artifact

    try:
        return await Artifact.get.aio(handle.name, version=version, project=project, domain=domain)
    except Exception as e:
        if _is_not_found(e):
            return None
        raise


async def published(
    handle: ArtifactHandle, version: str, *, project: str, domain: str, timeout: float = PUBLISH_TIMEOUT_S
):
    """The version of ``handle`` a build call declared, once the platform has published it.

    A call that ran publishes when the platform handles its success, so this waits briefly. A call
    that was a cache hit declares the same version as the call it reused, which already exists.
    """
    from flyte.remote import Artifact

    deadline = time.monotonic() + timeout
    delay = 0.2
    while True:
        try:
            return await Artifact.get.aio(handle.name, version=version, project=project, domain=domain)
        except Exception as e:
            if not _is_not_found(e):
                raise
        if time.monotonic() >= deadline:
            raise RuntimeError(
                f"{handle.name}@{version} was built, but it did not appear in the registry within {timeout:.0f}s. "
                f"Either artifact replication is off in this deployment, or this was a cache hit whose original "
                f"version has been deleted; rerun with --rebuild {handle.name}."
            )
        await asyncio.sleep(delay)
        delay = min(delay * 2, 5.0)


async def existing_by_range(
    handle: ArtifactHandle,
    selector: Mapping[str, List[str]],
    wanted: Optional[Set[str]] = None,
    *,
    project: str,
    domain: str,
) -> Dict[str, Any]:
    """The latest addressable version of every partition in ``selector``, keyed by partition key.

    One ``ListArtifacts`` call: the time dimension becomes a range from the smallest to the
    largest selected value, each string dimension a ``VALUE_IN``, and ``latest_per_partition``
    picks the newest version per partition. ``wanted`` narrows the result to those partition
    keys; by default every combination of the selector's values is wanted.
    """
    from flyte.remote import Artifact

    if not handle.dims:
        a = await find_latest(handle, {}, project=project, domain=domain)
        return {"": a} if a is not None else {}
    query: Dict[str, Any] = {}
    for d, t in handle.partitions.items():
        vals = sorted(set(selector.get(d, ())))
        if not vals:
            continue
        if isinstance(t, _Granularity):
            query[d] = (t.parse(vals[0]), t.parse(vals[-1]))
        else:
            query[d] = list(vals)
    # The time range spans partitions the selector skipped; keep only the ones asked for.
    if wanted is None:
        wanted = {partition_key(v, handle.dims) for v in product({d: list(selector.get(d, [])) for d in handle.dims})}
    found: Dict[str, Any] = {}
    async for a in Artifact.listall.aio(
        handle.name, project=project, domain=domain, partitions=query, latest_per_partition=True
    ):
        key = version_key(handle, a)
        if key in wanted and key not in found:
            found[key] = a
    return found


async def observed_values(
    handle: ArtifactHandle, fixed: Mapping[str, str], dim: str, *, project: str, domain: str
) -> List[str]:
    """Distinct canonical values of ``dim`` among published partitions matching ``fixed``.

    Served by the registry's partition index; an artifact with no schema yet has no values.
    """
    from flyte.remote import Artifact

    t = handle.partitions.get(dim, str)
    try:
        values = await Artifact.partition_values.aio(
            handle.name, dim, project=project, domain=domain, partitions=to_sdk_partitions(handle, fixed)
        )
    except Exception as e:
        if not _is_not_found(e):
            raise
        return []
    return sorted({format_value(t, v) for v in values})
