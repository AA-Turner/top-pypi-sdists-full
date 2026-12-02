from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetMarketplaceDealRoomSwitchBody")


@_attrs_define
class SetMarketplaceDealRoomSwitchBody:
    """
    Attributes:
        enabled (bool):
        buyer_checks_from_minor (int | Unset): docs/1068 §7 (Q11) — at or above this asking price (USD minor units) a
            buyer also needs approved KYC and a staff proof-of-funds check before a data room opens. 0 = every deal (the
            strict default). Omit to leave it unchanged.
    """

    enabled: bool
    buyer_checks_from_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        buyer_checks_from_minor = self.buyer_checks_from_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if buyer_checks_from_minor is not UNSET:
            field_dict["buyer_checks_from_minor"] = buyer_checks_from_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        buyer_checks_from_minor = d.pop("buyer_checks_from_minor", UNSET)

        set_marketplace_deal_room_switch_body = cls(
            enabled=enabled,
            buyer_checks_from_minor=buyer_checks_from_minor,
        )

        set_marketplace_deal_room_switch_body.additional_properties = d
        return set_marketplace_deal_room_switch_body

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
