from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteStackUpgradeRequest")


@_attrs_define
class SiteStackUpgradeRequest:
    """
    Attributes:
        php_version (str | Unset): A PHP version the site's plan offers; omitted = the plan's default. Example: 8.3.
    """

    php_version: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        php_version = self.php_version

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if php_version is not UNSET:
            field_dict["php_version"] = php_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        php_version = d.pop("php_version", UNSET)

        site_stack_upgrade_request = cls(
            php_version=php_version,
        )

        return site_stack_upgrade_request
