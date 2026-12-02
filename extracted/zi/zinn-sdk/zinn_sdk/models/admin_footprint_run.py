from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_footprint_run_scope import AdminFootprintRunScope
from ..models.admin_footprint_run_source import AdminFootprintRunSource
from ..models.admin_footprint_run_state import AdminFootprintRunState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminFootprintRun")


@_attrs_define
class AdminFootprintRun:
    """
    Attributes:
        id (UUID):
        state (AdminFootprintRunState):
        source (AdminFootprintRunSource):
        scope (AdminFootprintRunScope):
        sites_count (int):
        hosted_count (int):
        reachable_count (int):
        risk_count (int):
        started_at (datetime.datetime):
        score (int | None | Unset):
        grade (str | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    state: AdminFootprintRunState
    source: AdminFootprintRunSource
    scope: AdminFootprintRunScope
    sites_count: int
    hosted_count: int
    reachable_count: int
    risk_count: int
    started_at: datetime.datetime
    score: int | None | Unset = UNSET
    grade: str | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        state = self.state.value

        source = self.source.value

        scope = self.scope.value

        sites_count = self.sites_count

        hosted_count = self.hosted_count

        reachable_count = self.reachable_count

        risk_count = self.risk_count

        started_at = self.started_at.isoformat()

        score: int | None | Unset
        if isinstance(self.score, Unset):
            score = UNSET
        else:
            score = self.score

        grade = self.grade

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "state": state,
                "source": source,
                "scope": scope,
                "sites_count": sites_count,
                "hosted_count": hosted_count,
                "reachable_count": reachable_count,
                "risk_count": risk_count,
                "started_at": started_at,
            }
        )
        if score is not UNSET:
            field_dict["score"] = score
        if grade is not UNSET:
            field_dict["grade"] = grade
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = AdminFootprintRunState(d.pop("state"))

        source = AdminFootprintRunSource(d.pop("source"))

        scope = AdminFootprintRunScope(d.pop("scope"))

        sites_count = d.pop("sites_count")

        hosted_count = d.pop("hosted_count")

        reachable_count = d.pop("reachable_count")

        risk_count = d.pop("risk_count")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        def _parse_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        score = _parse_score(d.pop("score", UNSET))

        grade = d.pop("grade", UNSET)

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        admin_footprint_run = cls(
            id=id,
            state=state,
            source=source,
            scope=scope,
            sites_count=sites_count,
            hosted_count=hosted_count,
            reachable_count=reachable_count,
            risk_count=risk_count,
            started_at=started_at,
            score=score,
            grade=grade,
            finished_at=finished_at,
        )

        admin_footprint_run.additional_properties = d
        return admin_footprint_run

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
