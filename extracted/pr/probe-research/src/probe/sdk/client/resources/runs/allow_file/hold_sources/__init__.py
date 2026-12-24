"""Every HoldSource, in the order `probe run check` lists them, and the one it says in words (`LOST_OUTPUTS`)."""

from ..hold_source import HoldSource
from .changed_files import ChangedFileHolds
from .lost_outputs import LostOutputs
from .outputs import OutputHolds
from .snapshot import SnapshotHolds

HOLD_SOURCES: tuple[HoldSource, ...] = (ChangedFileHolds(), SnapshotHolds(), OutputHolds())
LOST_OUTPUTS = LostOutputs()

__all__ = ["HOLD_SOURCES", "LOST_OUTPUTS"]
