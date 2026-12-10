from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OrgSsoBrokerType0")


@_attrs_define
class OrgSsoBrokerType0:
    """What the identity broker holds right now, read back.

    Attributes:
        reachable (bool):
        exists (bool):
        enabled (bool): Enabled with signed assertions and untrusted e-mail.
    """

    reachable: bool
    exists: bool
    enabled: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reachable = self.reachable

        exists = self.exists

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reachable": reachable,
                "exists": exists,
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reachable = d.pop("reachable")

        exists = d.pop("exists")

        enabled = d.pop("enabled")

        org_sso_broker_type_0 = cls(
            reachable=reachable,
            exists=exists,
            enabled=enabled,
        )

        org_sso_broker_type_0.additional_properties = d
        return org_sso_broker_type_0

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
