"""Labels module."""
from __future__ import annotations
from enum import Enum
import typing
if typing.TYPE_CHECKING:
    import Ansys


class ShellSide(Enum):
    """
    
            Specifies a side on the shell body.
            
    """

    Unspecified = 0
    Top = 1
    Bottom = 2

