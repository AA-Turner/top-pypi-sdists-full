from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LaunchNetworkCardNewestItem")


@_attrs_define
class LaunchNetworkCardNewestItem:
    """
    Attributes:
        name (str):
        tagline (str):
        url (str): The launch page (https).
        logo (str): An https logo URL, or empty.
        went_live_at (datetime.datetime | None | Unset):
    """

    name: str
    tagline: str
    url: str
    logo: str
    went_live_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        tagline = self.tagline

        url = self.url

        logo = self.logo

        went_live_at: None | str | Unset
        if isinstance(self.went_live_at, Unset):
            went_live_at = UNSET
        elif isinstance(self.went_live_at, datetime.datetime):
            went_live_at = self.went_live_at.isoformat()
        else:
            went_live_at = self.went_live_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "tagline": tagline,
                "url": url,
                "logo": logo,
            }
        )
        if went_live_at is not UNSET:
            field_dict["went_live_at"] = went_live_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        tagline = d.pop("tagline")

        url = d.pop("url")

        logo = d.pop("logo")

        def _parse_went_live_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                went_live_at_type_0 = datetime.datetime.fromisoformat(data)

                return went_live_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        went_live_at = _parse_went_live_at(d.pop("went_live_at", UNSET))

        launch_network_card_newest_item = cls(
            name=name,
            tagline=tagline,
            url=url,
            logo=logo,
            went_live_at=went_live_at,
        )

        launch_network_card_newest_item.additional_properties = d
        return launch_network_card_newest_item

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
