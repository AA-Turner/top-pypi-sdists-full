from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceListingDealRoomSignaturesItem")


@_attrs_define
class MarketplaceListingDealRoomSignaturesItem:
    """
    Attributes:
        buyer_org_id (UUID):
        buyer_org_name (str):
        signer_name (str):
        locale (str):
        template_version (int):
        signed_at (datetime.datetime):
    """

    buyer_org_id: UUID
    buyer_org_name: str
    signer_name: str
    locale: str
    template_version: int
    signed_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        buyer_org_id = str(self.buyer_org_id)

        buyer_org_name = self.buyer_org_name

        signer_name = self.signer_name

        locale = self.locale

        template_version = self.template_version

        signed_at = self.signed_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "buyer_org_id": buyer_org_id,
                "buyer_org_name": buyer_org_name,
                "signer_name": signer_name,
                "locale": locale,
                "template_version": template_version,
                "signed_at": signed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        buyer_org_id = UUID(d.pop("buyer_org_id"))

        buyer_org_name = d.pop("buyer_org_name")

        signer_name = d.pop("signer_name")

        locale = d.pop("locale")

        template_version = d.pop("template_version")

        signed_at = datetime.datetime.fromisoformat(d.pop("signed_at"))

        marketplace_listing_deal_room_signatures_item = cls(
            buyer_org_id=buyer_org_id,
            buyer_org_name=buyer_org_name,
            signer_name=signer_name,
            locale=locale,
            template_version=template_version,
            signed_at=signed_at,
        )

        marketplace_listing_deal_room_signatures_item.additional_properties = d
        return marketplace_listing_deal_room_signatures_item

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
