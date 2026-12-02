from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminSitePhpVersionUpdate")


@_attrs_define
class AdminSitePhpVersionUpdate:
    """A staff switch of one site's PHP version. The customer's body plus a mandatory reason, recorded on the audit row.

    Attributes:
        version (str): A version offered for the site's product line (or the site's current one). Example: 7.4.
        reason (str): Why staff are changing it. Stored on the audit row. Example: ownCloud 10.16 refuses to run on PHP
            8.x.
    """

    version: str
    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        reason = d.pop("reason")

        admin_site_php_version_update = cls(
            version=version,
            reason=reason,
        )

        admin_site_php_version_update.additional_properties = d
        return admin_site_php_version_update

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
