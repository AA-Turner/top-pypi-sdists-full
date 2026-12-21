from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.php_version_status import PhpVersionStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="PhpVersionCatalogEntry")


@_attrs_define
class PhpVersionCatalogEntry:
    """One PHP version offered to new sites (public catalog).

    Attributes:
        version (str): The minor-version family. Example: 8.3.
        status (PhpVersionStatus): A PHP version's support tier — `active` (current, recommended), `hardened_legacy`
            (past upstream EOL but security-patched via CloudLinux alt-php), or `eol` (kept only because a grandfathered
            site still references it).
        is_default (bool): Whether this is the default version for new sites — of the queried product line when
            `product_line` was given, else true if it is a default on any line.
        product_lines (list[str]): The product-line codes this version is offered on.
        missing_extensions (list[str] | Unset): Floor PHP extensions this version does NOT carry on our fleet, so an
            application that needs one cannot run on it (PHP 8.6 -> `["ioncube_loader"]` until ionCube publishes a loader).
            The picker labels such a version ("no ionCube"), and `setSitePhpVersion` refuses a site whose application needs
            one with 422 `refusal.php.extensionUnavailable`. Empty for a version that has the full floor.
    """

    version: str
    status: PhpVersionStatus
    is_default: bool
    product_lines: list[str]
    missing_extensions: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        status = self.status.value

        is_default = self.is_default

        product_lines = self.product_lines

        missing_extensions: list[str] | Unset = UNSET
        if not isinstance(self.missing_extensions, Unset):
            missing_extensions = self.missing_extensions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "status": status,
                "is_default": is_default,
                "product_lines": product_lines,
            }
        )
        if missing_extensions is not UNSET:
            field_dict["missing_extensions"] = missing_extensions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        status = PhpVersionStatus(d.pop("status"))

        is_default = d.pop("is_default")

        product_lines = cast(list[str], d.pop("product_lines"))

        missing_extensions = cast(list[str], d.pop("missing_extensions", UNSET))

        php_version_catalog_entry = cls(
            version=version,
            status=status,
            is_default=is_default,
            product_lines=product_lines,
            missing_extensions=missing_extensions,
        )

        php_version_catalog_entry.additional_properties = d
        return php_version_catalog_entry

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
