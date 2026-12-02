from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceSearchCardFields")


@_attrs_define
class MarketplaceSearchCardFields:
    """s1006 (Q59). The listing's value for each FACET of the named `type` — Domain Rating, Trust Flow, link type, site
    language — unwrapped, keyed by field key (the `facets[].key` of the same response, whose labels translate them).
    Empty when no `type` is named. ⛔ Facet keys only: a facet is public by construction and a domain is never facetable,
    so this cannot widen what the endpoint publishes.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        marketplace_search_card_fields = cls()

        marketplace_search_card_fields.additional_properties = d
        return marketplace_search_card_fields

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
