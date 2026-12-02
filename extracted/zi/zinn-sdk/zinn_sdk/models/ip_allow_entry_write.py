from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="IpAllowEntryWrite")


@_attrs_define
class IpAllowEntryWrite:
    """
    Attributes:
        cidr (str): An address or a CIDR range. `0.0.0.0/0` and `::/0` are refused, as is anything broader than /8
            (IPv4) or /32 (IPv6). Both families are checked - rejecting only the IPv4 literal is how a list reads as
            restricted while the whole IPv6 internet is admitted. Example: 203.0.113.7.
        label (str):
        expires_at (datetime.datetime | None | Unset):
        enabled (bool | Unset):  Default: True.
    """

    cidr: str
    label: str
    expires_at: datetime.datetime | None | Unset = UNSET
    enabled: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cidr = self.cidr

        label = self.label

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cidr": cidr,
                "label": label,
            }
        )
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cidr = d.pop("cidr")

        label = d.pop("label")

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        enabled = d.pop("enabled", UNSET)

        ip_allow_entry_write = cls(
            cidr=cidr,
            label=label,
            expires_at=expires_at,
            enabled=enabled,
        )

        ip_allow_entry_write.additional_properties = d
        return ip_allow_entry_write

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
