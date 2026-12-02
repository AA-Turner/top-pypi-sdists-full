from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_application_reinstall_mode import SiteApplicationReinstallMode

T = TypeVar("T", bound="StaffSiteApplicationReinstallRequest")


@_attrs_define
class StaffSiteApplicationReinstallRequest:
    """
    Attributes:
        reason (str): Why staff are doing this. Stored in the audit row, never shown to the customer — it is read months
            later by someone asking why a site was rebuilt or removed.
        mode (SiteApplicationReinstallMode): `keep_database` — fresh files reconnected to the existing tables; `fresh` —
            files, data directory and tables cleared and the application installed from nothing. Both back the database and
            files up first.
        confirm_domain (str): The site's primary domain, typed by the customer (case-insensitive).
    """

    reason: str
    mode: SiteApplicationReinstallMode
    confirm_domain: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        mode = self.mode.value

        confirm_domain = self.confirm_domain

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
                "mode": mode,
                "confirm_domain": confirm_domain,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        mode = SiteApplicationReinstallMode(d.pop("mode"))

        confirm_domain = d.pop("confirm_domain")

        staff_site_application_reinstall_request = cls(
            reason=reason,
            mode=mode,
            confirm_domain=confirm_domain,
        )

        staff_site_application_reinstall_request.additional_properties = d
        return staff_site_application_reinstall_request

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
