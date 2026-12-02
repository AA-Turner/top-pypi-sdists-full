"""Persistent, mountable :class:`Volume` type for the Flyte SDK v2.

A ``Volume`` materializes as a mountable filesystem inside a task pod, backed
by an object-store bucket (immutable data chunks) plus a metadata index. The
index rides through the normal Flyte literal system as a Pydantic model, so
lineage, caching, fork, and clone are first-class.

Public surface::

    from flyteplugins.union.io import ROVolume, RWVolume, Volume

The mount stack (JuiceFS client, metadata stores, subprocess plumbing) lives
under :mod:`flyteplugins.union.io._internal` and is not part of the public API.
"""

from flyteplugins.union.io._base_volume import (
    BROKER_CHANNEL_LABEL,
    ActionRef,
    Volume,
    allow_volumes,
    with_local_flyteplugins,
)
from flyteplugins.union.io._block_volume import BlockVolume, ROBlockVolume
from flyteplugins.union.io._ro_volume import ROVolume
from flyteplugins.union.io._rw_volume import RWVolume

__all__ = [
    "BROKER_CHANNEL_LABEL",
    "ActionRef",
    "BlockVolume",
    "ROBlockVolume",
    "ROVolume",
    "RWVolume",
    "Volume",
    "allow_volumes",
    "with_local_flyteplugins",
]
