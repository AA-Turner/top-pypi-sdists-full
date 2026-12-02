from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_cdn_flat_tier import SiteCdnFlatTier
    from ..models.site_cdn_offer import SiteCdnOffer
    from ..models.site_cdn_offers_region_weights import SiteCdnOffersRegionWeights


T = TypeVar("T", bound="SiteCdnOffers")


@_attrs_define
class SiteCdnOffers:
    """
    Attributes:
        sellable (bool): Whether this platform owns the edge in front of this site, and therefore whether any of these
            offers can be sold on it. ⛔ It is decided by the deploy target, not by the product line: a mainstream site
            deployed to a reseller's shared hosting is already behind that vendor's edge, so selling it a CDN puts a second
            one in front of a site that has one — and every observable says the sale worked. When this is false the offers
            below are informational only and the surface must not offer a purchase.
        line (str): The site's product line, which is half the offer key.
        managed (bool): Whether this line's CDN is platform-managed footprint machinery. When true the customer neither
            chooses nor is told the vendor.
        offers (list[SiteCdnOffer]): In presentation order — never leading with the paid upsell.
        byo (list[SiteCdnOffer]): The same vendors, offered as the customer's own connected account.
        flat_tiers (list[SiteCdnFlatTier]): Empty on a managed line, where the CDN is already included.
        region_weights (SiteCdnOffersRegionWeights): How much allowance one gigabyte to each region spends, in micros of
            a base-region gigabyte. The base region is exactly 1000000.
    """

    sellable: bool
    line: str
    managed: bool
    offers: list[SiteCdnOffer]
    byo: list[SiteCdnOffer]
    flat_tiers: list[SiteCdnFlatTier]
    region_weights: SiteCdnOffersRegionWeights
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sellable = self.sellable

        line = self.line

        managed = self.managed

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        byo = []
        for byo_item_data in self.byo:
            byo_item = byo_item_data.to_dict()
            byo.append(byo_item)

        flat_tiers = []
        for flat_tiers_item_data in self.flat_tiers:
            flat_tiers_item = flat_tiers_item_data.to_dict()
            flat_tiers.append(flat_tiers_item)

        region_weights = self.region_weights.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sellable": sellable,
                "line": line,
                "managed": managed,
                "offers": offers,
                "byo": byo,
                "flat_tiers": flat_tiers,
                "region_weights": region_weights,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_flat_tier import SiteCdnFlatTier  # noqa: PLC0415
        from ..models.site_cdn_offer import SiteCdnOffer  # noqa: PLC0415
        from ..models.site_cdn_offers_region_weights import SiteCdnOffersRegionWeights  # noqa: PLC0415

        d = dict(src_dict)
        sellable = d.pop("sellable")

        line = d.pop("line")

        managed = d.pop("managed")

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = SiteCdnOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        byo = []
        _byo = d.pop("byo")
        for byo_item_data in _byo:
            byo_item = SiteCdnOffer.from_dict(byo_item_data)

            byo.append(byo_item)

        flat_tiers = []
        _flat_tiers = d.pop("flat_tiers")
        for flat_tiers_item_data in _flat_tiers:
            flat_tiers_item = SiteCdnFlatTier.from_dict(flat_tiers_item_data)

            flat_tiers.append(flat_tiers_item)

        region_weights = SiteCdnOffersRegionWeights.from_dict(d.pop("region_weights"))

        site_cdn_offers = cls(
            sellable=sellable,
            line=line,
            managed=managed,
            offers=offers,
            byo=byo,
            flat_tiers=flat_tiers,
            region_weights=region_weights,
        )

        site_cdn_offers.additional_properties = d
        return site_cdn_offers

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
