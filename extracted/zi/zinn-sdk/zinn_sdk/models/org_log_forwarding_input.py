from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="OrgLogForwardingInput")


@_attrs_define
class OrgLogForwardingInput:
    """
    Attributes:
        url (str): An https:// address, or syslog+tls://host[:port] (port 6514 when omitted).
        enabled (bool | Unset):  Default: True.
        rotate_secret (bool | Unset):  Default: False.
        include_site_logs (bool | Unset): Also forward site access and error logs. Left unchanged when omitted.
    """

    url: str
    enabled: bool | Unset = True
    rotate_secret: bool | Unset = False
    include_site_logs: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        enabled = self.enabled

        rotate_secret = self.rotate_secret

        include_site_logs = self.include_site_logs

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
            }
        )
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if rotate_secret is not UNSET:
            field_dict["rotate_secret"] = rotate_secret
        if include_site_logs is not UNSET:
            field_dict["include_site_logs"] = include_site_logs

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        enabled = d.pop("enabled", UNSET)

        rotate_secret = d.pop("rotate_secret", UNSET)

        include_site_logs = d.pop("include_site_logs", UNSET)

        org_log_forwarding_input = cls(
            url=url,
            enabled=enabled,
            rotate_secret=rotate_secret,
            include_site_logs=include_site_logs,
        )

        org_log_forwarding_input.additional_properties = d
        return org_log_forwarding_input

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
