"""Project root resolution — lib layer.

The rule lives in ``agent.lib.roots``; "project root" is the older name
for the instance root. Resolution order (first match wins):

  1. REFLECT_PROJECT env var (REFLECT_ROOT is an alias, read second).
       "reflect": {"command": "reflect-manage", "env": {"REFLECT_PROJECT": "/path/to/project"}}
  2. A walk up from the working directory to a folder whose
     agent/runtime/tracks/ exists and is not empty.
  3. The pointer file ~/.config/reflect/instance (one line, a path).
  4. Otherwise ``NoInstanceRoot``. There is no fallback to the folder
     the code was imported from.
"""
from __future__ import annotations

from pathlib import Path

from agent.lib.roots import NoInstanceRoot, instance_root

__all__ = ["NoInstanceRoot", "resolve_project_root"]


def resolve_project_root() -> Path:
    """Return the project (instance) root as an absolute Path.

    Raises ``NoInstanceRoot`` when no step of the order names one.
    """
    return instance_root()
