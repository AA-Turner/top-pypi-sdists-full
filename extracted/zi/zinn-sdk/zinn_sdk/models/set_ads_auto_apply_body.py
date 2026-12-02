from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetAdsAutoApplyBody")


@_attrs_define
class SetAdsAutoApplyBody:
    """
    Attributes:
        type_ (str):
        enabled (bool):
    """

    type_: str
    enabled: bool

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_

        enabled = self.enabled

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "type": type_,
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = d.pop("type")

        enabled = d.pop("enabled")

        set_ads_auto_apply_body = cls(
            type_=type_,
            enabled=enabled,
        )

        return set_ads_auto_apply_body
