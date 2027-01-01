from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StatedRelationships")


@_attrs_define
class StatedRelationships:
    """The people the sender states a relationship with.

    Attributes:
        owner (list[str] | Unset):
        requester (list[str] | Unset):
    """

    owner: list[str] | Unset = UNSET
    requester: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        owner: list[str] | Unset = UNSET
        if not isinstance(self.owner, Unset):
            owner = self.owner

        requester: list[str] | Unset = UNSET
        if not isinstance(self.requester, Unset):
            requester = self.requester

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if owner is not UNSET:
            field_dict["owner"] = owner
        if requester is not UNSET:
            field_dict["requester"] = requester

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        owner = cast(list[str], d.pop("owner", UNSET))

        requester = cast(list[str], d.pop("requester", UNSET))

        stated_relationships = cls(
            owner=owner,
            requester=requester,
        )

        stated_relationships.additional_properties = d
        return stated_relationships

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
