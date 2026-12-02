from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CdnCreditUpdate")


@_attrs_define
class CdnCreditUpdate:
    """
    Attributes:
        spend_cap_minor (int | Unset):
        auto_top_up (bool | Unset):
        auto_top_up_amount_minor (int | Unset):
    """

    spend_cap_minor: int | Unset = UNSET
    auto_top_up: bool | Unset = UNSET
    auto_top_up_amount_minor: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        spend_cap_minor = self.spend_cap_minor

        auto_top_up = self.auto_top_up

        auto_top_up_amount_minor = self.auto_top_up_amount_minor

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if spend_cap_minor is not UNSET:
            field_dict["spend_cap_minor"] = spend_cap_minor
        if auto_top_up is not UNSET:
            field_dict["auto_top_up"] = auto_top_up
        if auto_top_up_amount_minor is not UNSET:
            field_dict["auto_top_up_amount_minor"] = auto_top_up_amount_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        spend_cap_minor = d.pop("spend_cap_minor", UNSET)

        auto_top_up = d.pop("auto_top_up", UNSET)

        auto_top_up_amount_minor = d.pop("auto_top_up_amount_minor", UNSET)

        cdn_credit_update = cls(
            spend_cap_minor=spend_cap_minor,
            auto_top_up=auto_top_up,
            auto_top_up_amount_minor=auto_top_up_amount_minor,
        )

        return cdn_credit_update
