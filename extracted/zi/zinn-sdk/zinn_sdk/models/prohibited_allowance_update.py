from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ProhibitedAllowanceUpdate")


@_attrs_define
class ProhibitedAllowanceUpdate:
    """Any subset.

    Attributes:
        term (str | Unset):
        normalise_evasion (bool | Unset):
        note (str | Unset):
        enabled (bool | Unset):
    """

    term: str | Unset = UNSET
    normalise_evasion: bool | Unset = UNSET
    note: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term = self.term

        normalise_evasion = self.normalise_evasion

        note = self.note

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if term is not UNSET:
            field_dict["term"] = term
        if normalise_evasion is not UNSET:
            field_dict["normalise_evasion"] = normalise_evasion
        if note is not UNSET:
            field_dict["note"] = note
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        term = d.pop("term", UNSET)

        normalise_evasion = d.pop("normalise_evasion", UNSET)

        note = d.pop("note", UNSET)

        enabled = d.pop("enabled", UNSET)

        prohibited_allowance_update = cls(
            term=term,
            normalise_evasion=normalise_evasion,
            note=note,
            enabled=enabled,
        )

        prohibited_allowance_update.additional_properties = d
        return prohibited_allowance_update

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
