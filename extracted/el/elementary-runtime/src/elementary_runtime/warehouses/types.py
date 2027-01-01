from __future__ import annotations

from enum import Enum


class ElementaryComponent(str, Enum):
    RUNTIME = "RUNTIME"
    CLOUD = "CLOUD"
