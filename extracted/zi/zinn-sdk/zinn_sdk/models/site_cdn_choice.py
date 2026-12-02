from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cdn_choice_separates_sites import SiteCdnChoiceSeparatesSites
    from ..models.site_cdn_offer import SiteCdnOffer


T = TypeVar("T", bound="SiteCdnChoice")


@_attrs_define
class SiteCdnChoice:
    """
    Attributes:
        managed (bool): The platform chooses the **vendor**, and does not disclose which; `vendors` is then empty and a
            client renders no picker rather than a disabled one.

            ⛔ It is `false` on every line today, including Footprint-Free (owner ruling, 2026-09-09). A Footprint-Free
            customer chooses the CDN vendor exactly as V1 let them; what stays ours and undisclosed is **which account** of
            that vendor their site lands on, which is where the footprint actually comes from. Naming the vendor costs none
            of it — a `dig` reveals it in a second — while naming the account would defeat the rotation the line is sold on.
            The field remains because a future line may genuinely not offer the choice. Example: False.
        vendors (list[str]): Vendor keys with a usable account serving this organization. Example: ['bunnycdn',
            'cdn77'].
        default (str): The CDN vendor the platform will use when the customer names none — empty when the choice is left
            to the footprint balancer. On the Footprint-Free line this is `cloudflare` (owner decision, 2026-08-06): with
            Cloudflare the CDN *is* the DNS, and the Cloudflare account pool is the footprint moat the line is sold on. It
            is reported even though `vendors` is empty on that line, because it is what makes the `dns` answer below correct
            before the customer has touched a control — and it is **empty** when the organization's pool holds no Cloudflare
            account, since a default the pool cannot satisfy would fail at provisioning rather than here. Example:
            cloudflare.
        separates_sites (SiteCdnChoiceSeparatesSites | Unset): Per vendor in `vendors`: can two of **your** sites be
            placed on different accounts of it? This is the Footprint-Free promise stated as a fact about the pool, and it
            is arithmetic rather than a badge — measured 2026-09-09, three zones inside one Cloudflare account answer on one
            nameserver pair and a zone in another account answers on a different one, so a Cloudflare account *is* a
            nameserver identity. A vendor we hold one usable account of cannot separate anything: fifty sites on it all
            share it, and they are linkable to each other by a reverse-nameserver lookup.

            ⛔ A boolean, never a count. No account identifiers, no labels, no totals, and nothing about any other tenant's
            placement — a picker needs to know that a choice keeps the promise, not how much capacity sits behind it.

            ⛔ It is computed for the accounts serving **this** organization, so a customer whose own connected account is
            the only one is told `false` even where the platform pool is large. That is the true answer to their question,
            which is about their own sites. Example: {'cloudflare': True, 'fastly': False}.
        offers (list[SiteCdnOffer] | Unset): What each CDN on this product line **costs**, so the create wizard's
            selector can say whether a network is included or metered and at what per-GB price rather than only naming it.

            Sourced from the same catalogue the site's own CDN tab reads, so the two surfaces cannot disagree about what a
            network costs — a price compiled into the client bundle is the drift this endpoint was widened to remove.

            ⛔ On a **managed line** each entry omits `vendor` and `label` entirely, exactly as `GET
            /v1/sites/{siteId}/cdn/offers` does. A price is not a disclosure, but a vendor name is: an empty string still
            crosses the wire and still renders.
    """

    managed: bool
    vendors: list[str]
    default: str
    separates_sites: SiteCdnChoiceSeparatesSites | Unset = UNSET
    offers: list[SiteCdnOffer] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        vendors = self.vendors

        default = self.default

        separates_sites: dict[str, Any] | Unset = UNSET
        if not isinstance(self.separates_sites, Unset):
            separates_sites = self.separates_sites.to_dict()

        offers: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.offers, Unset):
            offers = []
            for offers_item_data in self.offers:
                offers_item = offers_item_data.to_dict()
                offers.append(offers_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "managed": managed,
                "vendors": vendors,
                "default": default,
            }
        )
        if separates_sites is not UNSET:
            field_dict["separates_sites"] = separates_sites
        if offers is not UNSET:
            field_dict["offers"] = offers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_choice_separates_sites import SiteCdnChoiceSeparatesSites  # noqa: PLC0415
        from ..models.site_cdn_offer import SiteCdnOffer  # noqa: PLC0415

        d = dict(src_dict)
        managed = d.pop("managed")

        vendors = cast(list[str], d.pop("vendors"))

        default = d.pop("default")

        _separates_sites = d.pop("separates_sites", UNSET)
        separates_sites: SiteCdnChoiceSeparatesSites | Unset
        if isinstance(_separates_sites, Unset):
            separates_sites = UNSET
        else:
            separates_sites = SiteCdnChoiceSeparatesSites.from_dict(_separates_sites)

        _offers = d.pop("offers", UNSET)
        offers: list[SiteCdnOffer] | Unset = UNSET
        if _offers is not UNSET:
            offers = []
            for offers_item_data in _offers:
                offers_item = SiteCdnOffer.from_dict(offers_item_data)

                offers.append(offers_item)

        site_cdn_choice = cls(
            managed=managed,
            vendors=vendors,
            default=default,
            separates_sites=separates_sites,
            offers=offers,
        )

        site_cdn_choice.additional_properties = d
        return site_cdn_choice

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
