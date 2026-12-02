from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.adoption_org_row_state import AdoptionOrgRowState

T = TypeVar("T", bound="AdoptionOrgRow")


@_attrs_define
class AdoptionOrgRow:
    """
    Attributes:
        org_id (UUID):
        name (str):
        type_ (str):
        status (str):
        lines (list[str]):
        state (AdoptionOrgRowState):
        lifetime (int): Times this organisation used it
        active_days (int): Separate days inside the window. Served alongside `state` so a reader can see WHY a row
            landed in its bucket instead of having to trust the classification.
        first_used_at (datetime.datetime | None):
        last_used_at (datetime.datetime | None):
        entitled (bool | None): `null` when the feature is ungated — not a question with an answer.
        paying (bool | None):
    """

    org_id: UUID
    name: str
    type_: str
    status: str
    lines: list[str]
    state: AdoptionOrgRowState
    lifetime: int
    active_days: int
    first_used_at: datetime.datetime | None
    last_used_at: datetime.datetime | None
    entitled: bool | None
    paying: bool | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        name = self.name

        type_ = self.type_

        status = self.status

        lines = self.lines

        state = self.state.value

        lifetime = self.lifetime

        active_days = self.active_days

        first_used_at: None | str
        if isinstance(self.first_used_at, datetime.datetime):
            first_used_at = self.first_used_at.isoformat()
        else:
            first_used_at = self.first_used_at

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        entitled: bool | None
        entitled = self.entitled

        paying: bool | None
        paying = self.paying

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "name": name,
                "type": type_,
                "status": status,
                "lines": lines,
                "state": state,
                "lifetime": lifetime,
                "active_days": active_days,
                "first_used_at": first_used_at,
                "last_used_at": last_used_at,
                "entitled": entitled,
                "paying": paying,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        type_ = d.pop("type")

        status = d.pop("status")

        lines = cast(list[str], d.pop("lines"))

        state = AdoptionOrgRowState(d.pop("state"))

        lifetime = d.pop("lifetime")

        active_days = d.pop("active_days")

        def _parse_first_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        first_used_at = _parse_first_used_at(d.pop("first_used_at"))

        def _parse_last_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at"))

        def _parse_entitled(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        entitled = _parse_entitled(d.pop("entitled"))

        def _parse_paying(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        paying = _parse_paying(d.pop("paying"))

        adoption_org_row = cls(
            org_id=org_id,
            name=name,
            type_=type_,
            status=status,
            lines=lines,
            state=state,
            lifetime=lifetime,
            active_days=active_days,
            first_used_at=first_used_at,
            last_used_at=last_used_at,
            entitled=entitled,
            paying=paying,
        )

        adoption_org_row.additional_properties = d
        return adoption_org_row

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
