from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareOutboundCheckBodyRowsItem")


@_attrs_define
class PostLeadStoreShareOutboundCheckBodyRowsItem:
    """
    Attributes:
        email (str):
        campaign (str): The campaign the row would be pushed under; it names the pool.
        country (str | Unset):
        address_source (str | Unset):
        request_id (str | Unset): Echoed back.
    """

    email: str
    campaign: str
    country: str | Unset = UNSET
    address_source: str | Unset = UNSET
    request_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        campaign = self.campaign

        country = self.country

        address_source = self.address_source

        request_id = self.request_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "campaign": campaign,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if address_source is not UNSET:
            field_dict["address_source"] = address_source
        if request_id is not UNSET:
            field_dict["request_id"] = request_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        campaign = d.pop("campaign")

        country = d.pop("country", UNSET)

        address_source = d.pop("address_source", UNSET)

        request_id = d.pop("request_id", UNSET)

        post_lead_store_share_outbound_check_body_rows_item = cls(
            email=email,
            campaign=campaign,
            country=country,
            address_source=address_source,
            request_id=request_id,
        )

        post_lead_store_share_outbound_check_body_rows_item.additional_properties = d
        return post_lead_store_share_outbound_check_body_rows_item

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
