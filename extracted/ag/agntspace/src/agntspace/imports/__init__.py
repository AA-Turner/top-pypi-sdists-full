"""Generic structured-data import — file → vault substrates.

Pipeline: a source **adapter** (CSV / Excel / SQLite / Access) reads a file
into a generic :class:`~agntspace.imports.adapters.base.RawDataset`; a
declarative :class:`~agntspace.imports.profile.Profile` (produced by the
guided visual mapper, or hand-written) says how its tables/columns map onto
Collections / knowledge-graph / Finance / tasks; the
:class:`~agntspace.imports.engine.ImportEngine` runs it two-phase
(``plan`` preview → ``apply`` commit), idempotent on each row's stable id.

The Access-specific extraction is isolated in the adapter; everything else is
platform-agnostic and unit-testable from a JSON ``RawDataset`` fixture.
"""

from agntspace.imports.adapters import RawDataset, load_source
from agntspace.imports.engine import ImportEngine
from agntspace.imports.introspect import introspect
from agntspace.imports.profile import Profile, auto_profile

__all__ = [
    "ImportEngine",
    "Profile",
    "RawDataset",
    "auto_profile",
    "introspect",
    "load_source",
]
