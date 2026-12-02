from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAdsAskBody")


@_attrs_define
class CreateAdsAskBody:
    """
    Attributes:
        question (str):
        org_id (UUID | Unset):
        connection_id (UUID | Unset): Narrow to one ad account.
        days (int | Unset):  Default: 30.
        locale (str | Unset): The answer's language, e.g. en, ar.
        focus_day (datetime.date | Unset): za-285: the chart point (day) the question was asked from.
    """

    question: str
    org_id: UUID | Unset = UNSET
    connection_id: UUID | Unset = UNSET
    days: int | Unset = 30
    locale: str | Unset = UNSET
    focus_day: datetime.date | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        question = self.question

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        connection_id: str | Unset = UNSET
        if not isinstance(self.connection_id, Unset):
            connection_id = str(self.connection_id)

        days = self.days

        locale = self.locale

        focus_day: str | Unset = UNSET
        if not isinstance(self.focus_day, Unset):
            focus_day = self.focus_day.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "question": question,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if days is not UNSET:
            field_dict["days"] = days
        if locale is not UNSET:
            field_dict["locale"] = locale
        if focus_day is not UNSET:
            field_dict["focus_day"] = focus_day

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        question = d.pop("question")

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _connection_id = d.pop("connection_id", UNSET)
        connection_id: UUID | Unset
        if isinstance(_connection_id, Unset):
            connection_id = UNSET
        else:
            connection_id = UUID(_connection_id)

        days = d.pop("days", UNSET)

        locale = d.pop("locale", UNSET)

        _focus_day = d.pop("focus_day", UNSET)
        focus_day: datetime.date | Unset
        if isinstance(_focus_day, Unset):
            focus_day = UNSET
        else:
            focus_day = datetime.date.fromisoformat(_focus_day)

        create_ads_ask_body = cls(
            question=question,
            org_id=org_id,
            connection_id=connection_id,
            days=days,
            locale=locale,
            focus_day=focus_day,
        )

        create_ads_ask_body.additional_properties = d
        return create_ads_ask_body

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
