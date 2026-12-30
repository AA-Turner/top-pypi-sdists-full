"""The outside tools whose data Probe copies."""

from __future__ import annotations

from ...compat import StrEnum


class MirrorSource(StrEnum):
    WANDB = "wandb"
    BENCHLING = "benchling"
    GOOGLE_DOCS = "google_docs"
