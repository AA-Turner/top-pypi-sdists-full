from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.deindex_isolation_state import DeindexIsolationState

if TYPE_CHECKING:
    from ..models.deindex_isolation_diagnosis import DeindexIsolationDiagnosis


T = TypeVar("T", bound="DeindexIsolation")


@_attrs_define
class DeindexIsolation:
    """
    Attributes:
        id (UUID):
        group_id (UUID):
        site_id (UUID):
        fqdn (str):
        state (DeindexIsolationState):
        diagnosis (DeindexIsolationDiagnosis): What the diagnosis found (the rule, the second check, how many paid
            checks) and, since the diagnosis report, the free checks on the site: `not_indexed_since` (ISO date), `phishing`
            (`flagged` / `clean` / `not_scanned`) with `phishing_verdict` and `phishing_reasons`, `downtime` (`found` /
            `clean` / `not_monitored`) with `downtime_incidents` (7 days) and `downtime_reasons`, and `other_causes`
            (`phishing`, `downtime` or `none_found`). A check that could not run says so (`not_scanned`, `not_monitored`),
            never `clean`. Isolations written before the report carry none of these keys.
        recipes_paused (int):
        created_at (datetime.datetime):
        undone_at (datetime.datetime | None):
    """

    id: UUID
    group_id: UUID
    site_id: UUID
    fqdn: str
    state: DeindexIsolationState
    diagnosis: DeindexIsolationDiagnosis
    recipes_paused: int
    created_at: datetime.datetime
    undone_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        group_id = str(self.group_id)

        site_id = str(self.site_id)

        fqdn = self.fqdn

        state = self.state.value

        diagnosis = self.diagnosis.to_dict()

        recipes_paused = self.recipes_paused

        created_at = self.created_at.isoformat()

        undone_at: None | str
        if isinstance(self.undone_at, datetime.datetime):
            undone_at = self.undone_at.isoformat()
        else:
            undone_at = self.undone_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "group_id": group_id,
                "site_id": site_id,
                "fqdn": fqdn,
                "state": state,
                "diagnosis": diagnosis,
                "recipes_paused": recipes_paused,
                "created_at": created_at,
                "undone_at": undone_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deindex_isolation_diagnosis import DeindexIsolationDiagnosis  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        group_id = UUID(d.pop("group_id"))

        site_id = UUID(d.pop("site_id"))

        fqdn = d.pop("fqdn")

        state = DeindexIsolationState(d.pop("state"))

        diagnosis = DeindexIsolationDiagnosis.from_dict(d.pop("diagnosis"))

        recipes_paused = d.pop("recipes_paused")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_undone_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undone_at_type_0 = datetime.datetime.fromisoformat(data)

                return undone_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undone_at = _parse_undone_at(d.pop("undone_at"))

        deindex_isolation = cls(
            id=id,
            group_id=group_id,
            site_id=site_id,
            fqdn=fqdn,
            state=state,
            diagnosis=diagnosis,
            recipes_paused=recipes_paused,
            created_at=created_at,
            undone_at=undone_at,
        )

        return deindex_isolation
