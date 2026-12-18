"""OrientedFace module."""
from __future__ import annotations
from enum import Enum
import typing
if typing.TYPE_CHECKING:
    import Ansys


class VolumePlacement(Enum):
    """
    Defines how volume will be added relative to the face normal.
    """

    Unspecified = 0
    Along = 1
    Opposite = 2

