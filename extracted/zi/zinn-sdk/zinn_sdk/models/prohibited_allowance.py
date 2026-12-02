from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ProhibitedAllowance")


@_attrs_define
class ProhibitedAllowance:
    """
    Attributes:
        id (UUID):
        term (str):
        enabled (bool):
        normalise_evasion (bool | Unset):
        note (str | Unset):
    """

    id: UUID
    term: str
    enabled: bool
    normalise_evasion: bool | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        term = self.term

        enabled = self.enabled

        normalise_evasion = self.normalise_evasion

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "term": term,
                "enabled": enabled,
            }
        )
        if normalise_evasion is not UNSET:
            field_dict["normalise_evasion"] = normalise_evasion
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        term = d.pop("term")

        enabled = d.pop("enabled")

        normalise_evasion = d.pop("normalise_evasion", UNSET)

        note = d.pop("note", UNSET)

        prohibited_allowance = cls(
            id=id,
            term=term,
            enabled=enabled,
            normalise_evasion=normalise_evasion,
            note=note,
        )

        prohibited_allowance.additional_properties = d
        return prohibited_allowance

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
