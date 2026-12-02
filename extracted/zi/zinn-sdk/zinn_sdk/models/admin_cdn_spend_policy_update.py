from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCdnSpendPolicyUpdate")


@_attrs_define
class AdminCdnSpendPolicyUpdate:
    """
    Attributes:
        observe_only (bool | Unset):
        site_cap_micros (int | Unset):
        note (str | Unset):
    """

    observe_only: bool | Unset = UNSET
    site_cap_micros: int | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        observe_only = self.observe_only

        site_cap_micros = self.site_cap_micros

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if observe_only is not UNSET:
            field_dict["observe_only"] = observe_only
        if site_cap_micros is not UNSET:
            field_dict["site_cap_micros"] = site_cap_micros
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        observe_only = d.pop("observe_only", UNSET)

        site_cap_micros = d.pop("site_cap_micros", UNSET)

        note = d.pop("note", UNSET)

        admin_cdn_spend_policy_update = cls(
            observe_only=observe_only,
            site_cap_micros=site_cap_micros,
            note=note,
        )

        admin_cdn_spend_policy_update.additional_properties = d
        return admin_cdn_spend_policy_update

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
