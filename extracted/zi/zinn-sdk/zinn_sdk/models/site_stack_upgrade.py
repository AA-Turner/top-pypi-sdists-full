from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteStackUpgrade")


@_attrs_define
class SiteStackUpgrade:
    """
    Attributes:
        site_id (UUID):
        stack_type (str):  Example: php.
        runtime (str):  Example: php.
        php_version (str):  Example: 8.3.
    """

    site_id: UUID
    stack_type: str
    runtime: str
    php_version: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        stack_type = self.stack_type

        runtime = self.runtime

        php_version = self.php_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "stack_type": stack_type,
                "runtime": runtime,
                "php_version": php_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        stack_type = d.pop("stack_type")

        runtime = d.pop("runtime")

        php_version = d.pop("php_version")

        site_stack_upgrade = cls(
            site_id=site_id,
            stack_type=stack_type,
            runtime=runtime,
            php_version=php_version,
        )

        site_stack_upgrade.additional_properties = d
        return site_stack_upgrade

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
