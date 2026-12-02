from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoCruxCollectionPeriodType0")


@_attrs_define
class SeoCruxCollectionPeriodType0:
    """
    Attributes:
        first_date (datetime.date | Unset):
        last_date (datetime.date | Unset):
    """

    first_date: datetime.date | Unset = UNSET
    last_date: datetime.date | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        first_date: str | Unset = UNSET
        if not isinstance(self.first_date, Unset):
            first_date = self.first_date.isoformat()

        last_date: str | Unset = UNSET
        if not isinstance(self.last_date, Unset):
            last_date = self.last_date.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if first_date is not UNSET:
            field_dict["first_date"] = first_date
        if last_date is not UNSET:
            field_dict["last_date"] = last_date

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _first_date = d.pop("first_date", UNSET)
        first_date: datetime.date | Unset
        if isinstance(_first_date, Unset):
            first_date = UNSET
        else:
            first_date = datetime.date.fromisoformat(_first_date)

        _last_date = d.pop("last_date", UNSET)
        last_date: datetime.date | Unset
        if isinstance(_last_date, Unset):
            last_date = UNSET
        else:
            last_date = datetime.date.fromisoformat(_last_date)

        seo_crux_collection_period_type_0 = cls(
            first_date=first_date,
            last_date=last_date,
        )

        seo_crux_collection_period_type_0.additional_properties = d
        return seo_crux_collection_period_type_0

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
