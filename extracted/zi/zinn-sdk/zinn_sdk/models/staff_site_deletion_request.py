from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StaffSiteDeletionRequest")


@_attrs_define
class StaffSiteDeletionRequest:
    """
    Attributes:
        reason (str): Why staff are doing this. Stored in the audit row, never shown to the customer — it is read months
            later by someone asking why a site was rebuilt or removed.
        confirm_domain (str): The site's primary domain, typed. Anything else is a `422`.
    """

    reason: str
    confirm_domain: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        confirm_domain = self.confirm_domain

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
                "confirm_domain": confirm_domain,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        confirm_domain = d.pop("confirm_domain")

        staff_site_deletion_request = cls(
            reason=reason,
            confirm_domain=confirm_domain,
        )

        staff_site_deletion_request.additional_properties = d
        return staff_site_deletion_request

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
