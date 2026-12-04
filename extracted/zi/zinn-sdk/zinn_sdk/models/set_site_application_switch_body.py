from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.set_site_application_switch_body_name import SetSiteApplicationSwitchBodyName

T = TypeVar("T", bound="SetSiteApplicationSwitchBody")


@_attrs_define
class SetSiteApplicationSwitchBody:
    """
    Attributes:
        name (SetSiteApplicationSwitchBodyName): Which switch. `maintenance` only where `offers_maintenance` is true.
        enabled (bool):  Example: True.
    """

    name: SetSiteApplicationSwitchBodyName
    enabled: bool

    def to_dict(self) -> dict[str, Any]:
        name = self.name.value

        enabled = self.enabled

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = SetSiteApplicationSwitchBodyName(d.pop("name"))

        enabled = d.pop("enabled")

        set_site_application_switch_body = cls(
            name=name,
            enabled=enabled,
        )

        return set_site_application_switch_body
