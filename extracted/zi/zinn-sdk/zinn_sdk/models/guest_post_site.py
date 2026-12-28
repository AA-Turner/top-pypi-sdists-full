from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.guest_post_site_placement import GuestPostSitePlacement
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.guest_post_site_metrics import GuestPostSiteMetrics
    from ..models.guest_post_site_niches_item import GuestPostSiteNichesItem
    from ..models.guest_post_site_offers_item import GuestPostSiteOffersItem
    from ..models.guest_post_site_signals import GuestPostSiteSignals
    from ..models.guest_post_site_verified_traffic import GuestPostSiteVerifiedTraffic


T = TypeVar("T", bound="GuestPostSite")


@_attrs_define
class GuestPostSite:
    """One guest-post site from ZinnHub's feed (GUESTFEED1114). Signed in, `revealed` is true, `domain` and `domain_ascii`
    always carry the real site, and `name` and `sample_url` carry it where the site has them (otherwise null); on the
    public list all four are null and `revealed` is false.

        Attributes:
            site_uid (str):
            label (str): The public name, "Site" and its number (e.g. "Site 12").
            revealed (bool):
            currency (str):
            offers (list[GuestPostSiteOffersItem]):
            placement (GuestPostSitePlacement | Unset): What is sold. `press_release_syndication` is a press release
                syndicated onto a section of a news or finance site (not an editorial guest post); `open_platform` is a post on
                a site anyone can sign up or apply to publish on. Every surface labels both so.
            domain (None | str | Unset):
            domain_ascii (None | str | Unset):
            name (None | str | Unset):
            sample_url (None | str | Unset):
            language (None | str | Unset):
            country (None | str | Unset):
            general_niche (None | str | Unset):
            link_type (None | str | Unset):
            sponsored_label (None | str | Unset):
            turnaround_days (int | None | Unset):
            max_links (int | None | Unset):
            word_count_min (int | None | Unset):
            revisions (int | None | Unset):
            price_from_minor (int | None | Unset):
            dr (int | None | Unset):
            metrics (GuestPostSiteMetrics | Unset):
            verified_traffic (GuestPostSiteVerifiedTraffic | Unset):
            niches (list[GuestPostSiteNichesItem] | Unset):
            labels (list[str] | Unset):
            last_checked (datetime.date | None | Unset): The day the feed last measured this site (shows it per row).
            signals (GuestPostSiteSignals | Unset): DA, TF, CF, spam score and monthly traffic, flat; null where not
                measured.
    """

    site_uid: str
    label: str
    revealed: bool
    currency: str
    offers: list[GuestPostSiteOffersItem]
    placement: GuestPostSitePlacement | Unset = UNSET
    domain: None | str | Unset = UNSET
    domain_ascii: None | str | Unset = UNSET
    name: None | str | Unset = UNSET
    sample_url: None | str | Unset = UNSET
    language: None | str | Unset = UNSET
    country: None | str | Unset = UNSET
    general_niche: None | str | Unset = UNSET
    link_type: None | str | Unset = UNSET
    sponsored_label: None | str | Unset = UNSET
    turnaround_days: int | None | Unset = UNSET
    max_links: int | None | Unset = UNSET
    word_count_min: int | None | Unset = UNSET
    revisions: int | None | Unset = UNSET
    price_from_minor: int | None | Unset = UNSET
    dr: int | None | Unset = UNSET
    metrics: GuestPostSiteMetrics | Unset = UNSET
    verified_traffic: GuestPostSiteVerifiedTraffic | Unset = UNSET
    niches: list[GuestPostSiteNichesItem] | Unset = UNSET
    labels: list[str] | Unset = UNSET
    last_checked: datetime.date | None | Unset = UNSET
    signals: GuestPostSiteSignals | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_uid = self.site_uid

        label = self.label

        revealed = self.revealed

        currency = self.currency

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        placement: str | Unset = UNSET
        if not isinstance(self.placement, Unset):
            placement = self.placement.value

        domain: None | str | Unset
        if isinstance(self.domain, Unset):
            domain = UNSET
        else:
            domain = self.domain

        domain_ascii: None | str | Unset
        if isinstance(self.domain_ascii, Unset):
            domain_ascii = UNSET
        else:
            domain_ascii = self.domain_ascii

        name: None | str | Unset
        if isinstance(self.name, Unset):
            name = UNSET
        else:
            name = self.name

        sample_url: None | str | Unset
        if isinstance(self.sample_url, Unset):
            sample_url = UNSET
        else:
            sample_url = self.sample_url

        language: None | str | Unset
        if isinstance(self.language, Unset):
            language = UNSET
        else:
            language = self.language

        country: None | str | Unset
        if isinstance(self.country, Unset):
            country = UNSET
        else:
            country = self.country

        general_niche: None | str | Unset
        if isinstance(self.general_niche, Unset):
            general_niche = UNSET
        else:
            general_niche = self.general_niche

        link_type: None | str | Unset
        if isinstance(self.link_type, Unset):
            link_type = UNSET
        else:
            link_type = self.link_type

        sponsored_label: None | str | Unset
        if isinstance(self.sponsored_label, Unset):
            sponsored_label = UNSET
        else:
            sponsored_label = self.sponsored_label

        turnaround_days: int | None | Unset
        if isinstance(self.turnaround_days, Unset):
            turnaround_days = UNSET
        else:
            turnaround_days = self.turnaround_days

        max_links: int | None | Unset
        if isinstance(self.max_links, Unset):
            max_links = UNSET
        else:
            max_links = self.max_links

        word_count_min: int | None | Unset
        if isinstance(self.word_count_min, Unset):
            word_count_min = UNSET
        else:
            word_count_min = self.word_count_min

        revisions: int | None | Unset
        if isinstance(self.revisions, Unset):
            revisions = UNSET
        else:
            revisions = self.revisions

        price_from_minor: int | None | Unset
        if isinstance(self.price_from_minor, Unset):
            price_from_minor = UNSET
        else:
            price_from_minor = self.price_from_minor

        dr: int | None | Unset
        if isinstance(self.dr, Unset):
            dr = UNSET
        else:
            dr = self.dr

        metrics: dict[str, Any] | Unset = UNSET
        if not isinstance(self.metrics, Unset):
            metrics = self.metrics.to_dict()

        verified_traffic: dict[str, Any] | Unset = UNSET
        if not isinstance(self.verified_traffic, Unset):
            verified_traffic = self.verified_traffic.to_dict()

        niches: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.niches, Unset):
            niches = []
            for niches_item_data in self.niches:
                niches_item = niches_item_data.to_dict()
                niches.append(niches_item)

        labels: list[str] | Unset = UNSET
        if not isinstance(self.labels, Unset):
            labels = self.labels

        last_checked: None | str | Unset
        if isinstance(self.last_checked, Unset):
            last_checked = UNSET
        elif isinstance(self.last_checked, datetime.date):
            last_checked = self.last_checked.isoformat()
        else:
            last_checked = self.last_checked

        signals: dict[str, Any] | Unset = UNSET
        if not isinstance(self.signals, Unset):
            signals = self.signals.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_uid": site_uid,
                "label": label,
                "revealed": revealed,
                "currency": currency,
                "offers": offers,
            }
        )
        if placement is not UNSET:
            field_dict["placement"] = placement
        if domain is not UNSET:
            field_dict["domain"] = domain
        if domain_ascii is not UNSET:
            field_dict["domain_ascii"] = domain_ascii
        if name is not UNSET:
            field_dict["name"] = name
        if sample_url is not UNSET:
            field_dict["sample_url"] = sample_url
        if language is not UNSET:
            field_dict["language"] = language
        if country is not UNSET:
            field_dict["country"] = country
        if general_niche is not UNSET:
            field_dict["general_niche"] = general_niche
        if link_type is not UNSET:
            field_dict["link_type"] = link_type
        if sponsored_label is not UNSET:
            field_dict["sponsored_label"] = sponsored_label
        if turnaround_days is not UNSET:
            field_dict["turnaround_days"] = turnaround_days
        if max_links is not UNSET:
            field_dict["max_links"] = max_links
        if word_count_min is not UNSET:
            field_dict["word_count_min"] = word_count_min
        if revisions is not UNSET:
            field_dict["revisions"] = revisions
        if price_from_minor is not UNSET:
            field_dict["price_from_minor"] = price_from_minor
        if dr is not UNSET:
            field_dict["dr"] = dr
        if metrics is not UNSET:
            field_dict["metrics"] = metrics
        if verified_traffic is not UNSET:
            field_dict["verified_traffic"] = verified_traffic
        if niches is not UNSET:
            field_dict["niches"] = niches
        if labels is not UNSET:
            field_dict["labels"] = labels
        if last_checked is not UNSET:
            field_dict["last_checked"] = last_checked
        if signals is not UNSET:
            field_dict["signals"] = signals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.guest_post_site_metrics import GuestPostSiteMetrics  # noqa: PLC0415
        from ..models.guest_post_site_niches_item import GuestPostSiteNichesItem  # noqa: PLC0415
        from ..models.guest_post_site_offers_item import GuestPostSiteOffersItem  # noqa: PLC0415
        from ..models.guest_post_site_signals import GuestPostSiteSignals  # noqa: PLC0415
        from ..models.guest_post_site_verified_traffic import GuestPostSiteVerifiedTraffic  # noqa: PLC0415

        d = dict(src_dict)
        site_uid = d.pop("site_uid")

        label = d.pop("label")

        revealed = d.pop("revealed")

        currency = d.pop("currency")

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = GuestPostSiteOffersItem.from_dict(offers_item_data)

            offers.append(offers_item)

        _placement = d.pop("placement", UNSET)
        placement: GuestPostSitePlacement | Unset
        if isinstance(_placement, Unset):
            placement = UNSET
        else:
            placement = GuestPostSitePlacement(_placement)

        def _parse_domain(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        domain = _parse_domain(d.pop("domain", UNSET))

        def _parse_domain_ascii(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        domain_ascii = _parse_domain_ascii(d.pop("domain_ascii", UNSET))

        def _parse_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        name = _parse_name(d.pop("name", UNSET))

        def _parse_sample_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        sample_url = _parse_sample_url(d.pop("sample_url", UNSET))

        def _parse_language(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        language = _parse_language(d.pop("language", UNSET))

        def _parse_country(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        country = _parse_country(d.pop("country", UNSET))

        def _parse_general_niche(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        general_niche = _parse_general_niche(d.pop("general_niche", UNSET))

        def _parse_link_type(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        link_type = _parse_link_type(d.pop("link_type", UNSET))

        def _parse_sponsored_label(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        sponsored_label = _parse_sponsored_label(d.pop("sponsored_label", UNSET))

        def _parse_turnaround_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        turnaround_days = _parse_turnaround_days(d.pop("turnaround_days", UNSET))

        def _parse_max_links(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_links = _parse_max_links(d.pop("max_links", UNSET))

        def _parse_word_count_min(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        word_count_min = _parse_word_count_min(d.pop("word_count_min", UNSET))

        def _parse_revisions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        revisions = _parse_revisions(d.pop("revisions", UNSET))

        def _parse_price_from_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        price_from_minor = _parse_price_from_minor(d.pop("price_from_minor", UNSET))

        def _parse_dr(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        dr = _parse_dr(d.pop("dr", UNSET))

        _metrics = d.pop("metrics", UNSET)
        metrics: GuestPostSiteMetrics | Unset
        if isinstance(_metrics, Unset):
            metrics = UNSET
        else:
            metrics = GuestPostSiteMetrics.from_dict(_metrics)

        _verified_traffic = d.pop("verified_traffic", UNSET)
        verified_traffic: GuestPostSiteVerifiedTraffic | Unset
        if isinstance(_verified_traffic, Unset):
            verified_traffic = UNSET
        else:
            verified_traffic = GuestPostSiteVerifiedTraffic.from_dict(_verified_traffic)

        _niches = d.pop("niches", UNSET)
        niches: list[GuestPostSiteNichesItem] | Unset = UNSET
        if _niches is not UNSET:
            niches = []
            for niches_item_data in _niches:
                niches_item = GuestPostSiteNichesItem.from_dict(niches_item_data)

                niches.append(niches_item)

        labels = cast(list[str], d.pop("labels", UNSET))

        def _parse_last_checked(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_type_0 = datetime.date.fromisoformat(data)

                return last_checked_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        last_checked = _parse_last_checked(d.pop("last_checked", UNSET))

        _signals = d.pop("signals", UNSET)
        signals: GuestPostSiteSignals | Unset
        if isinstance(_signals, Unset):
            signals = UNSET
        else:
            signals = GuestPostSiteSignals.from_dict(_signals)

        guest_post_site = cls(
            site_uid=site_uid,
            label=label,
            revealed=revealed,
            currency=currency,
            offers=offers,
            placement=placement,
            domain=domain,
            domain_ascii=domain_ascii,
            name=name,
            sample_url=sample_url,
            language=language,
            country=country,
            general_niche=general_niche,
            link_type=link_type,
            sponsored_label=sponsored_label,
            turnaround_days=turnaround_days,
            max_links=max_links,
            word_count_min=word_count_min,
            revisions=revisions,
            price_from_minor=price_from_minor,
            dr=dr,
            metrics=metrics,
            verified_traffic=verified_traffic,
            niches=niches,
            labels=labels,
            last_checked=last_checked,
            signals=signals,
        )

        guest_post_site.additional_properties = d
        return guest_post_site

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
