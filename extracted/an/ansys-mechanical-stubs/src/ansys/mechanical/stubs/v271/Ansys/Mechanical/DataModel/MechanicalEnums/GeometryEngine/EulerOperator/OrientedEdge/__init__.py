"""OrientedEdge module."""
from __future__ import annotations
from enum import Enum
import typing
if typing.TYPE_CHECKING:
    import Ansys


class FacePlacement(Enum):
    """
    Defines on which side the face is present when oriented along the edge with "up" as the same direction as the intended face normal.
    """

    Unspecified = 0
    Left = 1
    Right = 2

