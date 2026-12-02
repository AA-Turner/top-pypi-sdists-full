from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceLatestCardTaxonomy")


@_attrs_define
class MarketplaceLatestCardTaxonomy:
    """The listing's taxonomy values (option KEYS, not labels) for the keys it declares: `platform`, `site_type`,
    `store_type`, `niche` (strings) and `monetization` (array). A key the listing does not declare is absent.

        Attributes:
            platform (str | Unset):
            site_type (str | Unset):
            store_type (str | Unset):
            niche (str | Unset):
            monetization (list[str] | Unset):
    """

    platform: str | Unset = UNSET
    site_type: str | Unset = UNSET
    store_type: str | Unset = UNSET
    niche: str | Unset = UNSET
    monetization: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        platform = self.platform

        site_type = self.site_type

        store_type = self.store_type

        niche = self.niche

        monetization: list[str] | Unset = UNSET
        if not isinstance(self.monetization, Unset):
            monetization = self.monetization

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if platform is not UNSET:
            field_dict["platform"] = platform
        if site_type is not UNSET:
            field_dict["site_type"] = site_type
        if store_type is not UNSET:
            field_dict["store_type"] = store_type
        if niche is not UNSET:
            field_dict["niche"] = niche
        if monetization is not UNSET:
            field_dict["monetization"] = monetization

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        platform = d.pop("platform", UNSET)

        site_type = d.pop("site_type", UNSET)

        store_type = d.pop("store_type", UNSET)

        niche = d.pop("niche", UNSET)

        monetization = cast(list[str], d.pop("monetization", UNSET))

        marketplace_latest_card_taxonomy = cls(
            platform=platform,
            site_type=site_type,
            store_type=store_type,
            niche=niche,
            monetization=monetization,
        )

        marketplace_latest_card_taxonomy.additional_properties = d
        return marketplace_latest_card_taxonomy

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
