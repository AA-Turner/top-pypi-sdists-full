from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="Entitlements")


@_attrs_define
class Entitlements:
    """The effective grants for a plan — feature flags (`bool`), quotas (`int`) and tier codes (`string`), keyed by the
    entitlement catalogue codes (docs/18). A free-form map by design: the key set is the entitlement catalogue, which
    versions independently of this API.

    A quota value of `-1` is the canonical **unlimited** sentinel (no cap) — never the string `"unlimited"`; consumers
    treat any negative quota as unbounded. Trial-eligible plans also carry a derived `trial_days` quota (the plan's free
    trial length in days); it is absent on plans that do not offer a trial, which a consumer reads as `0`.

        Example:
            {'footprint_free': True, 'max_sites': 25, 'backup_retention_days': 30, 'trial_days': 7}

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        entitlements = cls()

        entitlements.additional_properties = d
        return entitlements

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
