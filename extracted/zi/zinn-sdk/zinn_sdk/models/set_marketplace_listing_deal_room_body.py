from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SetMarketplaceListingDealRoomBody")


@_attrs_define
class SetMarketplaceListingDealRoomBody:
    """
    Attributes:
        nda_required (bool):
        hide_identity (bool):
    """

    nda_required: bool
    hide_identity: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        nda_required = self.nda_required

        hide_identity = self.hide_identity

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "nda_required": nda_required,
                "hide_identity": hide_identity,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        nda_required = d.pop("nda_required")

        hide_identity = d.pop("hide_identity")

        set_marketplace_listing_deal_room_body = cls(
            nda_required=nda_required,
            hide_identity=hide_identity,
        )

        set_marketplace_listing_deal_room_body.additional_properties = d
        return set_marketplace_listing_deal_room_body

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
