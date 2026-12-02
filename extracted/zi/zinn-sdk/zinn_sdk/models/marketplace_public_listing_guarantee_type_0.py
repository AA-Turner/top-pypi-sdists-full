from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_guarantee_term import MarketplaceGuaranteeTerm

T = TypeVar("T", bound="MarketplacePublicListingGuaranteeType0")


@_attrs_define
class MarketplacePublicListingGuaranteeType0:
    """The free replacement guarantee on a link listing (owner [A129]/[A282], 2026-11-26): the seller replaces a link that
    goes down inside the term, free. Twelve months when the seller set none; a monthly rental is guaranteed for its paid
    period; never longer than `link_duration`. `heading` and `label` are in the requested locale. Null for a listing
    type that sells no link.

        Attributes:
            term (MarketplaceGuaranteeTerm): A free replacement guarantee term (owner [A129]/[A282]). `paid_period` is the
                only term of a monthly rental.
            months (int | None): Null = lifetime or the paid rental period.
            seller_set (bool):
            heading (str):
            label (str):
    """

    term: MarketplaceGuaranteeTerm
    months: int | None
    seller_set: bool
    heading: str
    label: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        term = self.term.value

        months: int | None
        months = self.months

        seller_set = self.seller_set

        heading = self.heading

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "term": term,
                "months": months,
                "seller_set": seller_set,
                "heading": heading,
                "label": label,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        term = MarketplaceGuaranteeTerm(d.pop("term"))

        def _parse_months(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        months = _parse_months(d.pop("months"))

        seller_set = d.pop("seller_set")

        heading = d.pop("heading")

        label = d.pop("label")

        marketplace_public_listing_guarantee_type_0 = cls(
            term=term,
            months=months,
            seller_set=seller_set,
            heading=heading,
            label=label,
        )

        marketplace_public_listing_guarantee_type_0.additional_properties = d
        return marketplace_public_listing_guarantee_type_0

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
