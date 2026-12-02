from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminNewsCountsRow")


@_attrs_define
class AdminNewsCountsRow:
    """
    Attributes:
        pending (int):
        confirmed (int):
        unsubscribed (int):
        source (str | Unset):
        locale (str | Unset):
    """

    pending: int
    confirmed: int
    unsubscribed: int
    source: str | Unset = UNSET
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pending = self.pending

        confirmed = self.confirmed

        unsubscribed = self.unsubscribed

        source = self.source

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pending": pending,
                "confirmed": confirmed,
                "unsubscribed": unsubscribed,
            }
        )
        if source is not UNSET:
            field_dict["source"] = source
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pending = d.pop("pending")

        confirmed = d.pop("confirmed")

        unsubscribed = d.pop("unsubscribed")

        source = d.pop("source", UNSET)

        locale = d.pop("locale", UNSET)

        admin_news_counts_row = cls(
            pending=pending,
            confirmed=confirmed,
            unsubscribed=unsubscribed,
            source=source,
            locale=locale,
        )

        admin_news_counts_row.additional_properties = d
        return admin_news_counts_row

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
