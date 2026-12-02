from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetSiteCdnProfileManagedBody")


@_attrs_define
class SetSiteCdnProfileManagedBody:
    """
    Attributes:
        managed (bool): `true` to have us keep the recommended profile applied; `false` to go back to reporting drift
            and changing nothing.
    """

    managed: bool

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "managed": managed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        managed = d.pop("managed")

        set_site_cdn_profile_managed_body = cls(
            managed=managed,
        )

        return set_site_cdn_profile_managed_body
