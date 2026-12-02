from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminGoogleAdsDownloadsItem")


@_attrs_define
class AdminGoogleAdsDownloadsItem:
    """
    Attributes:
        at (datetime.datetime | Unset):
        actor (str | Unset):
        list_key (str | Unset):
        rows (int | Unset):
    """

    at: datetime.datetime | Unset = UNSET
    actor: str | Unset = UNSET
    list_key: str | Unset = UNSET
    rows: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        actor = self.actor

        list_key = self.list_key

        rows = self.rows

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if at is not UNSET:
            field_dict["at"] = at
        if actor is not UNSET:
            field_dict["actor"] = actor
        if list_key is not UNSET:
            field_dict["list_key"] = list_key
        if rows is not UNSET:
            field_dict["rows"] = rows

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        actor = d.pop("actor", UNSET)

        list_key = d.pop("list_key", UNSET)

        rows = d.pop("rows", UNSET)

        admin_google_ads_downloads_item = cls(
            at=at,
            actor=actor,
            list_key=list_key,
            rows=rows,
        )

        admin_google_ads_downloads_item.additional_properties = d
        return admin_google_ads_downloads_item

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
