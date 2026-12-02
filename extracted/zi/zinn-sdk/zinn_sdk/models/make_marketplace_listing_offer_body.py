from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MakeMarketplaceListingOfferBody")


@_attrs_define
class MakeMarketplaceListingOfferBody:
    """
    Attributes:
        amount_minor (int):
        terms (str | Unset):
        valid_days (int | Unset):
        org_id (UUID | Unset):
    """

    amount_minor: int
    terms: str | Unset = UNSET
    valid_days: int | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        terms = self.terms

        valid_days = self.valid_days

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
            }
        )
        if terms is not UNSET:
            field_dict["terms"] = terms
        if valid_days is not UNSET:
            field_dict["valid_days"] = valid_days
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        terms = d.pop("terms", UNSET)

        valid_days = d.pop("valid_days", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        make_marketplace_listing_offer_body = cls(
            amount_minor=amount_minor,
            terms=terms,
            valid_days=valid_days,
            org_id=org_id,
        )

        make_marketplace_listing_offer_body.additional_properties = d
        return make_marketplace_listing_offer_body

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
