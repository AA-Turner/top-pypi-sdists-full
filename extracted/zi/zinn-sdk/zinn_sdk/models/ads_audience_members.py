from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsAudienceMembers")


@_attrs_define
class AdsAudienceMembers:
    """
    Attributes:
        wanted (int | Unset):
        at_network (int | Unset):
        to_add (int | Unset):
        to_remove (int | Unset):
    """

    wanted: int | Unset = UNSET
    at_network: int | Unset = UNSET
    to_add: int | Unset = UNSET
    to_remove: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wanted = self.wanted

        at_network = self.at_network

        to_add = self.to_add

        to_remove = self.to_remove

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if wanted is not UNSET:
            field_dict["wanted"] = wanted
        if at_network is not UNSET:
            field_dict["at_network"] = at_network
        if to_add is not UNSET:
            field_dict["to_add"] = to_add
        if to_remove is not UNSET:
            field_dict["to_remove"] = to_remove

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        wanted = d.pop("wanted", UNSET)

        at_network = d.pop("at_network", UNSET)

        to_add = d.pop("to_add", UNSET)

        to_remove = d.pop("to_remove", UNSET)

        ads_audience_members = cls(
            wanted=wanted,
            at_network=at_network,
            to_add=to_add,
            to_remove=to_remove,
        )

        ads_audience_members.additional_properties = d
        return ads_audience_members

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
