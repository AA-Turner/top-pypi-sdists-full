"""Reusable IO for inspecting a published :class:`Volume` — the engine behind
``flyte explore volume``.

:class:`VolumeExplore` resolves a Volume off a run/action (or a serialized
value), downloads its metadata index, walks its lineage, and steps to the
parent version. It has **no CLI or TUI dependencies**, so it's usable directly
from a notebook or script::

    ve = await VolumeExplore.from_action(run_name="r", action_name="a0")
    await ve.download_index("/tmp/index.db")
    chain = await ve.lineage()
    parent = await ve.parent()

The CLI (``flyte explore volume``) is a thin presentation layer on top of this.
"""

from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterator, List, Optional, Tuple

from flyte._logging import logger as _logger

from flyteplugins.union._cloud_env import S3_SCHEME, align_region, region_for

if TYPE_CHECKING:
    # Imported lazily at runtime (inside the methods that build Volumes) so that
    # ``import flyteplugins.union.remote`` doesn't eagerly drag in the whole
    # Volume / JuiceFS stack for callers that only want, say, ApiKey.
    from flyteplugins.union.io import ROVolume, Volume

_MAX_LINEAGE_DEPTH = 100


class VolumeResolveError(RuntimeError):
    """No (or ambiguous) Volume-typed value could be resolved on an action."""


class VolumeExplore:
    """A resolved :class:`Volume` plus the IO to inspect and walk its lineage.

    Construct via :meth:`from_action` (resolve off a run/action), :meth:`from_volume_value`
    (wrap an in-hand Volume), or :meth:`from_volume_json` (a serialized value on disk).
    """

    def __init__(self, volume: Volume, *, op_label: Optional[str] = None) -> None:
        self.volume = volume
        #: How the value was addressed on its producing action (e.g. ``"o0"`` or
        #: ``"vol (input)"``); ``None`` when not resolved from an action.
        self.op_label = op_label

    # --- construction --------------------------------------------------------

    @classmethod
    async def from_action(cls, *, run_name: str, action_name: str, op_name: Optional[str] = None) -> "VolumeExplore":
        """Resolve the Volume to explore off ``run/action``.

        With ``op_name`` set it's matched against the action's **outputs first,
        then inputs**; omitted, the action's Volume-typed values are discovered,
        preferring outputs. A unique match wins; multiple raise
        :class:`VolumeResolveError`.
        """
        outputs_pb, inputs_pb = await _fetch_action_io(run_name=run_name, action_name=action_name)
        vol, op_label = _resolve(outputs_pb, inputs_pb, run_name=run_name, action_name=action_name, op_name=op_name)
        return cls(_as_published(vol), op_label=op_label)

    @classmethod
    def from_volume_value(cls, volume: Volume) -> "VolumeExplore":
        return cls(volume)

    @classmethod
    def from_volume_json(cls, path: "str | Path") -> "VolumeExplore":
        """Load a serialized Volume value (``.json``) from disk."""
        from flyteplugins.union.io import Volume

        data = json.loads(Path(path).read_text())
        return cls(_as_published(Volume.model_validate(data)))

    # --- IO ------------------------------------------------------------------

    async def download_index(self, dest: str) -> None:
        """Download this Volume's metadata index to ``dest`` (local path)."""
        if self.volume.index is None:
            raise VolumeResolveError(f"Volume {self.volume.name!r} has no published index — nothing to explore.")
        await _download_index(self.volume.index, dest)

    async def lineage(self, *, current_reader: Optional[Any] = None) -> List[dict]:
        """Full version chain, newest first, walked via ``parent_produced_by.locator``.

        ``current_reader`` (any object with an async ``summary()``) supplies the
        *current* version's live stats; without it, the Volume's stored
        ``used_bytes`` / ``inode_count`` are used.
        """
        return await _build_lineage(self.volume, current_reader=current_reader)

    async def parent(self) -> "Optional[VolumeExplore]":
        """The immediate parent version as a new :class:`VolumeExplore`, or ``None``."""
        ref = getattr(self.volume, "parent_produced_by", None)
        if ref is None or not ref.locator:
            return None
        # ``_load_volume_metadata`` blocks on a network download — keep it off
        # the event loop so a live TUI stays responsive while walking lineage.
        parent_vol = await asyncio.to_thread(_load_volume_metadata, ref.locator)
        return None if parent_vol is None else VolumeExplore(parent_vol)

    def provenance(self) -> dict:
        """Producer + parent-producer action refs (flattened for display)."""
        return {
            "produced_by": _action_ref_dict(getattr(self.volume, "produced_by", None)),
            "parent_produced_by": _action_ref_dict(getattr(self.volume, "parent_produced_by", None)),
        }

    @staticmethod
    def lineage_has_navigable_parent(lineage: List[dict]) -> bool:
        """True iff the immediate parent in ``lineage`` can actually be opened —
        it loaded (no ``error``), has its own index, and is a *distinct* version."""
        if len(lineage) < 2:
            return False
        parent = lineage[1]
        if "error" in parent or not parent.get("index_path"):
            return False
        return parent.get("index_path") != lineage[0].get("index_path")


# --- resolution -------------------------------------------------------------


async def _fetch_action_io(*, run_name: str, action_name: str):
    """Return the ``(outputs, inputs)`` literal protos for an action.

    Goes through the public :class:`~flyte.remote.ActionDetails` API rather than
    the raw run-service client: ``ActionDetails.outputs()`` / ``.inputs()`` fetch
    and cache the action's IO, and we read the raw literal protos straight off the
    returned ``ActionOutputs.pb2`` / ``ActionInputs.pb2``. We deliberately use the
    *protos* (not the reverse-transformed native tuple) because the native value
    is a structural stand-in reconstructed from the IDL — we want our own
    :class:`Volume` class, which :func:`_literal_as_volume` decodes from the
    msgpack literal.

    ``outputs()`` raises ``RuntimeError`` when a *terminal* action simply has no
    outputs (it can't tell that apart from "not finished yet"), so we treat that
    as an empty output set — a Volume may still ride on the inputs. ``inputs()``
    returns ``None`` when there are none.
    """
    from flyte.remote._action import ActionDetails
    from flyteidl2.task import common_pb2

    details = await ActionDetails.get.aio(run_name=run_name, name=action_name)

    try:
        action_outputs = await details.outputs()
        outputs_pb = action_outputs.pb2
    except RuntimeError:
        outputs_pb = common_pb2.Outputs()

    action_inputs = await details.inputs()
    inputs_pb = action_inputs.pb2 if action_inputs is not None else common_pb2.Inputs()

    return outputs_pb, inputs_pb


def _resolve(outputs_pb, inputs_pb, *, run_name: str, action_name: str, op_name: Optional[str]) -> Tuple[Volume, str]:
    """Pick the Volume to explore from an action's output/input literals.

    Returns ``(volume, op_label)``. Raises :class:`VolumeResolveError` when no
    Volume is found or the choice is ambiguous.
    """
    sources = (("output", outputs_pb), ("input", inputs_pb))

    def _label(kind: str, name: str) -> str:
        return name if kind == "output" else f"{name} (input)"

    # 1. Explicit op_name that deserializes as a Volume (outputs win).
    if op_name:
        for kind, pb in sources:
            vol = _named_volume(pb, op_name)
            if vol is not None:
                return vol, _label(kind, op_name)

    # 2. Discover Volume-typed values, preferring outputs, then inputs. (Also the
    #    fall-through when an explicit op_name named a non-Volume.)
    for kind, pb in sources:
        vols = list(_all_volumes(pb))
        if len(vols) == 1:
            name, vol = vols[0]
            if op_name:
                _logger.info("%r is not a Volume; opening the action's %s %r instead.", op_name, kind, name)
            return vol, _label(kind, name)
        if len(vols) > 1:
            listing = ", ".join(f"--op-name {name}" for name, _ in vols)
            raise VolumeResolveError(f"Action {action_name!r} has several Volume {kind}s. Pick one: {listing}.")

    available = {kind: [lit.name for lit in pb.literals] for kind, pb in sources}
    hint = f"op_name {op_name!r} matched a non-Volume or nothing" if op_name else "no op_name given"
    raise VolumeResolveError(
        f"No Volume-typed value found on action {action_name!r} of run {run_name!r} ({hint}). "
        f"Values present — outputs: {available['output'] or '(none)'}, inputs: {available['input'] or '(none)'}."
    )


def _named_volume(pb, op_name: str) -> Optional[Volume]:
    for lit in pb.literals:
        if lit.name == op_name:
            return _literal_as_volume(lit)
    return None


def _all_volumes(pb) -> Iterator[Tuple[str, Volume]]:
    for lit in pb.literals:
        vol = _literal_as_volume(lit)
        if vol is not None:
            yield lit.name, vol


def _literal_as_volume(literal) -> Optional[Volume]:
    """Decode a literal as a :class:`Volume`, or ``None`` if it isn't one.

    A Volume rides as a msgpack-tagged scalar binary (flyte v2's Pydantic wire
    format). We require ``name`` + ``bucket`` so non-Volume pydantic models
    don't masquerade as Volumes.
    """
    try:
        binary = literal.value.scalar.binary
    except AttributeError:
        return None
    if binary.tag != "msgpack":
        return None
    try:
        import msgpack  # vendored by flyte v2; ``flyteidl2`` depends on it.

        from flyteplugins.union.io import Volume

        data = msgpack.unpackb(binary.value, raw=False)
        if not isinstance(data, dict):
            return None
        # Prefer the explicit ``kind`` discriminator; fall back to the
        # name+bucket heuristic for volumes published before it existed.
        is_volume = data.get("kind") == "flyte.volume/v1" or ("name" in data and "bucket" in data)
        if not is_volume:
            return None
        return Volume.model_validate(data)
    except Exception:
        return None


# --- lineage ----------------------------------------------------------------


async def _build_lineage(vol: Volume, *, current_reader: Optional[Any]) -> List[dict]:
    """Full lineage chain, walked via ``parent_produced_by.locator``.

    Each published version persists its Volume value as a metadata object;
    following the locator chain recovers the entire history offline. The current
    version's stats come from ``current_reader`` when given, else from the
    Volume's stored stats. Bounded by :data:`_MAX_LINEAGE_DEPTH` + a cycle guard.
    """
    if current_reader is not None:
        summary = await current_reader.summary()
        total_inodes: Optional[int] = summary.total_inodes
        used_bytes: Optional[int] = summary.used_bytes
    else:
        total_inodes = vol.inode_count
        used_bytes = vol.used_bytes

    chain: List[dict] = [
        {
            "label": "current",
            "name": vol.name,
            "index_path": getattr(vol.index, "path", None),
            "total_inodes": total_inodes,
            "used_bytes": used_bytes,
            "message": getattr(vol, "message", None),
            "produced_by": _action_ref_dict(getattr(vol, "produced_by", None)),
        }
    ]

    ref = getattr(vol, "parent_produced_by", None)
    seen: set[str] = set()
    depth = 0
    while ref is not None and ref.locator and ref.locator not in seen and depth < _MAX_LINEAGE_DEPTH:
        seen.add(ref.locator)
        depth += 1
        parent = await asyncio.to_thread(_load_volume_metadata, ref.locator)
        if parent is None:
            chain.append(
                {
                    "label": "parent" if depth == 1 else "ancestor",
                    "name": "(failed to load)",
                    "index_path": None,
                    "error": f"could not read metadata at {ref.locator}",
                }
            )
            break
        chain.append(
            {
                "label": "parent" if depth == 1 else "ancestor",
                "name": parent.name,
                "index_path": getattr(parent.index, "path", None),
                "total_inodes": parent.inode_count,
                "used_bytes": parent.used_bytes,
                "message": parent.message,
                "produced_by": _action_ref_dict(parent.produced_by),
            }
        )
        ref = parent.parent_produced_by
    return chain


def _load_volume_metadata(locator: str) -> Optional[Volume]:
    """Download + parse a published Volume metadata object. ``None`` on any
    failure — lineage is best-effort and must never break exploration."""
    from flyte.io import File

    from flyteplugins.union.io import Volume

    local: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(prefix="vol-meta-", suffix=".json", delete=False) as tmp:
            local = tmp.name
        File.from_existing_remote(locator).download_sync(local)
        return Volume.model_validate(json.loads(Path(local).read_text()))
    except Exception:
        return None
    finally:
        if local:
            try:
                Path(local).unlink()
            except OSError:
                pass


def _action_ref_dict(ref) -> Optional[dict]:
    """Flatten an :class:`ActionRef` to a plain dict for display."""
    if ref is None:
        return None
    return {
        "action": ref.name,
        "run": ref.run_name,
        "op": ref.output_name,
        "project": ref.project,
        "domain": ref.domain,
    }


def _as_published(vol: "Volume") -> "ROVolume":
    """A Volume decoded from a run or a file is a published version: give it that class.

    Decoding yields the base :class:`Volume`, whose ``fork()`` returns another
    base Volume, without ``finalize()``. As an :class:`ROVolume` (or
    ``ROBlockVolume``) it forks into an ``RWVolume``, the same as a volume
    loaded with ``Volume.from_locator``.
    """
    from flyteplugins.union.io._base_volume import _coerce_class
    from flyteplugins.union.io._ro_volume import _ro_class_for

    return _coerce_class(vol, _ro_class_for(vol))


# --- index download ---------------------------------------------------------


async def _download_index(index_file, local_path: str) -> None:
    """Download a :class:`flyte.io.File` to a local path.

    The download pulls credentials from the standard chain (env / ``~/.aws``
    / instance profile for S3, ADC for GCS). Flyte v2's dataproxy currently only
    signs *upload* URLs, so laptop callers need direct read access to the
    metadata-bucket prefix.
    """
    src_path = getattr(index_file, "path", None)
    local_src = _as_local_path(src_path) if src_path else None
    if local_src is not None:
        import shutil

        shutil.copy2(local_src, local_path)
        return
    # obstore defaults to us-east-1 if neither the profile nor AWS_REGION carries
    # one — and a cross-region bucket then returns BareRedirect. Discover the
    # region from the bucket and set it before the download.
    if isinstance(src_path, str) and src_path.startswith(S3_SCHEME):
        await asyncio.to_thread(_ensure_aws_region_for_bucket, src_path)
    # Async download keeps the event loop free — the explore TUI downloads
    # ancestor indexes while the app is live.
    await index_file.download(local_path)


def _ensure_aws_region_for_bucket(s3_url: str) -> None:
    """Best-effort: point every AWS client at the bucket's region, unless one is set."""
    align_region(region_for(s3_url))


def _as_local_path(p: str) -> Optional[str]:
    """Return a filesystem path if ``p`` is local (``file://`` or bare), else None."""
    if p.startswith("file://"):
        return p[len("file://") :]
    if "://" in p:
        return None
    return p
