from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListSitePhpLimitOverridesResponse200DataItem")


@_attrs_define
class ListSitePhpLimitOverridesResponse200DataItem:
    """
    Attributes:
        directive (str): The php.ini directive raised (e.g. `memory_limit`).
        value (str): The raised ceiling, as php.ini text.
        reason (str): Why the exception was made. Never blank.
        set_by (str): The staff actor who granted it.
        expires_at (datetime.datetime): When it lapses. Always in the future for a listed row.
    """

    directive: str
    value: str
    reason: str
    set_by: str
    expires_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        directive = self.directive

        value = self.value

        reason = self.reason

        set_by = self.set_by

        expires_at = self.expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "directive": directive,
                "value": value,
                "reason": reason,
                "setBy": set_by,
                "expiresAt": expires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        directive = d.pop("directive")

        value = d.pop("value")

        reason = d.pop("reason")

        set_by = d.pop("setBy")

        expires_at = datetime.datetime.fromisoformat(d.pop("expiresAt"))

        list_site_php_limit_overrides_response_200_data_item = cls(
            directive=directive,
            value=value,
            reason=reason,
            set_by=set_by,
            expires_at=expires_at,
        )

        list_site_php_limit_overrides_response_200_data_item.additional_properties = d
        return list_site_php_limit_overrides_response_200_data_item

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
