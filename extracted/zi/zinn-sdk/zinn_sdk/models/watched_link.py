from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WatchedLink")


@_attrs_define
class WatchedLink:
    """One link the customer expects to exist: the page `source_url` should link to this domain. `target_url` pins the page
    it should point at; blank means any page on the domain. `anchor` is the text it should carry; blank means any.

        Attributes:
            source_url (str):
            target_url (str | Unset):
            anchor (str | Unset):
    """

    source_url: str
    target_url: str | Unset = UNSET
    anchor: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_url = self.source_url

        target_url = self.target_url

        anchor = self.anchor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_url": source_url,
            }
        )
        if target_url is not UNSET:
            field_dict["target_url"] = target_url
        if anchor is not UNSET:
            field_dict["anchor"] = anchor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_url = d.pop("source_url")

        target_url = d.pop("target_url", UNSET)

        anchor = d.pop("anchor", UNSET)

        watched_link = cls(
            source_url=source_url,
            target_url=target_url,
            anchor=anchor,
        )

        watched_link.additional_properties = d
        return watched_link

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
