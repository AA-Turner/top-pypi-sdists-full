from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePhpHardeningUpdate")


@_attrs_define
class SitePhpHardeningUpdate:
    """Turn runtime hardening on or off for one site.

    Example:
        {'enabled': False, 'reason': "the client's upload plugin moves a .php template into place"}

    Attributes:
        enabled (bool):
        reason (str | Unset): **Required when `enabled` is false**, ignored otherwise. What broke and what was seen, so
            whoever reads it in a month can tell whether it is still true.
    """

    enabled: bool
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        reason = d.pop("reason", UNSET)

        site_php_hardening_update = cls(
            enabled=enabled,
            reason=reason,
        )

        site_php_hardening_update.additional_properties = d
        return site_php_hardening_update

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
