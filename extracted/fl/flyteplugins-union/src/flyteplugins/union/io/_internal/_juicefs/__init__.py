"""JuiceFS-backed implementation of :class:`_VolumeBackend`."""

from flyteplugins.union.io._internal._juicefs._backend import (
    _CLIENT_VERSION,
    JuiceFSVolumeBackend,
)

__all__ = ["_CLIENT_VERSION", "JuiceFSVolumeBackend"]
