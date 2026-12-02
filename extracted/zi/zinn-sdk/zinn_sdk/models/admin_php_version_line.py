from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminPhpVersionLine")


@_attrs_define
class AdminPhpVersionLine:
    """One PHP version's state on one product line (staff view).

    Attributes:
        line (str): The product-line code. Example: mainstream.
        allowed (bool): Whether the version is offered to new sites on this line.
        is_default (bool): Whether it is this line's default for new sites.
        site_count (int): Sites on this line effectively running this version (incl. grandfathered).
    """

    line: str
    allowed: bool
    is_default: bool
    site_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        line = self.line

        allowed = self.allowed

        is_default = self.is_default

        site_count = self.site_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line": line,
                "allowed": allowed,
                "is_default": is_default,
                "site_count": site_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        line = d.pop("line")

        allowed = d.pop("allowed")

        is_default = d.pop("is_default")

        site_count = d.pop("site_count")

        admin_php_version_line = cls(
            line=line,
            allowed=allowed,
            is_default=is_default,
            site_count=site_count,
        )

        admin_php_version_line.additional_properties = d
        return admin_php_version_line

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
