from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CreateConnectorPairingResponse201")


@_attrs_define
class CreateConnectorPairingResponse201:
    """
    Attributes:
        code (str):
        expires_at (datetime.datetime):
        plugin_slug (str):
    """

    code: str
    expires_at: datetime.datetime
    plugin_slug: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        expires_at = self.expires_at.isoformat()

        plugin_slug = self.plugin_slug

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "expires_at": expires_at,
                "plugin_slug": plugin_slug,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        plugin_slug = d.pop("plugin_slug")

        create_connector_pairing_response_201 = cls(
            code=code,
            expires_at=expires_at,
            plugin_slug=plugin_slug,
        )

        create_connector_pairing_response_201.additional_properties = d
        return create_connector_pairing_response_201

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
