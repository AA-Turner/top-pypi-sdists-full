from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_grow_suggestion_kind import AdsGrowSuggestionKind
from ..models.ads_grow_suggestion_status import AdsGrowSuggestionStatus

if TYPE_CHECKING:
    from ..models.ads_grow_suggestion_detail import AdsGrowSuggestionDetail


T = TypeVar("T", bound="AdsGrowSuggestion")


@_attrs_define
class AdsGrowSuggestion:
    """One weekly "Suggestion to grow" (za-85). `detail` depends on `kind`; money in integer micros with `currency`.

    Attributes:
        id (UUID):
        connection_id (UUID):
        week (datetime.date): The Monday of the suggestion's week.
        kind (AdsGrowSuggestionKind):
        key (str):
        rank (int):
        detail (AdsGrowSuggestionDetail):
        status (AdsGrowSuggestionStatus):
        decided_by (str):
        decided_at (datetime.datetime | None):
    """

    id: UUID
    connection_id: UUID
    week: datetime.date
    kind: AdsGrowSuggestionKind
    key: str
    rank: int
    detail: AdsGrowSuggestionDetail
    status: AdsGrowSuggestionStatus
    decided_by: str
    decided_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        week = self.week.isoformat()

        kind = self.kind.value

        key = self.key

        rank = self.rank

        detail = self.detail.to_dict()

        status = self.status.value

        decided_by = self.decided_by

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "week": week,
                "kind": kind,
                "key": key,
                "rank": rank,
                "detail": detail,
                "status": status,
                "decided_by": decided_by,
                "decided_at": decided_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_grow_suggestion_detail import AdsGrowSuggestionDetail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        week = datetime.date.fromisoformat(d.pop("week"))

        kind = AdsGrowSuggestionKind(d.pop("kind"))

        key = d.pop("key")

        rank = d.pop("rank")

        detail = AdsGrowSuggestionDetail.from_dict(d.pop("detail"))

        status = AdsGrowSuggestionStatus(d.pop("status"))

        decided_by = d.pop("decided_by")

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        ads_grow_suggestion = cls(
            id=id,
            connection_id=connection_id,
            week=week,
            kind=kind,
            key=key,
            rank=rank,
            detail=detail,
            status=status,
            decided_by=decided_by,
            decided_at=decided_at,
        )

        ads_grow_suggestion.additional_properties = d
        return ads_grow_suggestion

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
