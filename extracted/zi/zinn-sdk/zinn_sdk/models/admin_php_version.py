from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.php_availability import PhpAvailability
from ..models.php_version_status import PhpVersionStatus

if TYPE_CHECKING:
    from ..models.admin_php_version_line import AdminPhpVersionLine


T = TypeVar("T", bound="AdminPhpVersion")


@_attrs_define
class AdminPhpVersion:
    """One catalog PHP version across every product line (staff view).

    Attributes:
        version (str):  Example: 8.3.
        status (PhpVersionStatus): A PHP version's support tier — `active` (current, recommended), `hardened_legacy`
            (past upstream EOL but security-patched via CloudLinux alt-php), or `eol` (kept only because a grandfathered
            site still references it).
        product_lines (list[AdminPhpVersionLine]):
        availability (PhpAvailability): Whether the worker fleet actually has this PHP family. `unknown` is a first-
            class value: no host has reported a readable handler list (a new environment, or a fleet-wide agent outage), so
            the platform says so rather than claiming the runtime is missing. Adding a version records availability — it
            never installs anything.
        installed_on (int): Worker hosts reporting this PHP family installed. Always `0` when `availability` is
            `unknown` — that is an absence of evidence, not a count.
    """

    version: str
    status: PhpVersionStatus
    product_lines: list[AdminPhpVersionLine]
    availability: PhpAvailability
    installed_on: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        status = self.status.value

        product_lines = []
        for product_lines_item_data in self.product_lines:
            product_lines_item = product_lines_item_data.to_dict()
            product_lines.append(product_lines_item)

        availability = self.availability.value

        installed_on = self.installed_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "status": status,
                "product_lines": product_lines,
                "availability": availability,
                "installed_on": installed_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_php_version_line import AdminPhpVersionLine  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        status = PhpVersionStatus(d.pop("status"))

        product_lines = []
        _product_lines = d.pop("product_lines")
        for product_lines_item_data in _product_lines:
            product_lines_item = AdminPhpVersionLine.from_dict(product_lines_item_data)

            product_lines.append(product_lines_item)

        availability = PhpAvailability(d.pop("availability"))

        installed_on = d.pop("installed_on")

        admin_php_version = cls(
            version=version,
            status=status,
            product_lines=product_lines,
            availability=availability,
            installed_on=installed_on,
        )

        admin_php_version.additional_properties = d
        return admin_php_version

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
