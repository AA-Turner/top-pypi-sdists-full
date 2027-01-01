"""Source-time contracts, distinct from primary keys and warehouse layout."""

from dataclasses import dataclass

from segmentstream.authoring._errors import invalid
from segmentstream.authoring._options import Partitioning, _Daily
from segmentstream.warehouse._configuration import require_warehouse_identifier


def _keys(value: tuple[str, ...]) -> None:
    if not isinstance(value, tuple) or len(set(value)) != len(value):
        raise invalid("replace_by requires a tuple of unique column names.")
    for column in value:
        try:
            require_warehouse_identifier(column, description="replacement scope column")
        except (ValueError, TypeError) as error:
            raise invalid(str(error)) from error


@dataclass(frozen=True, kw_only=True)
class Latest:
    replace_by: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _keys(self.replace_by)


@dataclass(frozen=True, kw_only=True)
class Historical:
    partitioning: _Daily
    replace_by: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.partitioning, Partitioning.Daily):
            raise invalid("Historical requires Daily partitioning.")
        _keys(self.replace_by)
        if self.partitioning.column in self.replace_by:
            raise invalid("The date partition is already part of the replacement scope.")


@dataclass(frozen=True, kw_only=True)
class SnapshotHistory:
    scope_by: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _keys(self.scope_by)

    @property
    def replace_by(self) -> tuple[str, ...]:
        """Common internal scope contract; snapshots do not replace prior observations."""
        return self.scope_by


class IngestionMode:
    Latest = Latest
    Historical = Historical
    SnapshotHistory = SnapshotHistory


type IngestionModeChoice = Latest | Historical | SnapshotHistory
