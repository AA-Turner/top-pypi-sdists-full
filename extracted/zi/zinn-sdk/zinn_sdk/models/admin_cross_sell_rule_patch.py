from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCrossSellRulePatch")


@_attrs_define
class AdminCrossSellRulePatch:
    """
    Attributes:
        holder_lines (list[str] | Unset):
        offer_extra_code (str | Unset):
        enabled (bool | Unset):
        priority (int | Unset):
    """

    holder_lines: list[str] | Unset = UNSET
    offer_extra_code: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    priority: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        holder_lines: list[str] | Unset = UNSET
        if not isinstance(self.holder_lines, Unset):
            holder_lines = self.holder_lines

        offer_extra_code = self.offer_extra_code

        enabled = self.enabled

        priority = self.priority

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if holder_lines is not UNSET:
            field_dict["holder_lines"] = holder_lines
        if offer_extra_code is not UNSET:
            field_dict["offer_extra_code"] = offer_extra_code
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if priority is not UNSET:
            field_dict["priority"] = priority

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        holder_lines = cast(list[str], d.pop("holder_lines", UNSET))

        offer_extra_code = d.pop("offer_extra_code", UNSET)

        enabled = d.pop("enabled", UNSET)

        priority = d.pop("priority", UNSET)

        admin_cross_sell_rule_patch = cls(
            holder_lines=holder_lines,
            offer_extra_code=offer_extra_code,
            enabled=enabled,
            priority=priority,
        )

        return admin_cross_sell_rule_patch
