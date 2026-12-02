from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_landing_page_problems_item import AdsLandingPageProblemsItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsLandingPage")


@_attrs_define
class AdsLandingPage:
    """One ad final URL's last daily check (LPDIAG2, docs/1006 §41).

    Attributes:
        url (str):
        checked (bool): false — the page could not be read that day.
        status (int): The HTTP status after redirects (0 = not read).
        ad_groups (list[str]):
        problems (list[AdsLandingPageProblemsItem]): The `why` of each finding on this page.
        final_url (str | Unset):
        lang (str | Unset): The page's <html lang>.
        h1 (str | Unset):
        cta_above_fold (bool | None | Unset):
        lcp_ms (int | None | Unset): Mobile largest contentful paint.
        cls_milli (int | None | Unset): Mobile layout shift x 1000.
        google_below (int | Unset): Keywords Google rates BELOW_AVERAGE for the landing page here (its own rating, which
            lags a fixed page).
    """

    url: str
    checked: bool
    status: int
    ad_groups: list[str]
    problems: list[AdsLandingPageProblemsItem]
    final_url: str | Unset = UNSET
    lang: str | Unset = UNSET
    h1: str | Unset = UNSET
    cta_above_fold: bool | None | Unset = UNSET
    lcp_ms: int | None | Unset = UNSET
    cls_milli: int | None | Unset = UNSET
    google_below: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        checked = self.checked

        status = self.status

        ad_groups = self.ad_groups

        problems = []
        for problems_item_data in self.problems:
            problems_item = problems_item_data.value
            problems.append(problems_item)

        final_url = self.final_url

        lang = self.lang

        h1 = self.h1

        cta_above_fold: bool | None | Unset
        if isinstance(self.cta_above_fold, Unset):
            cta_above_fold = UNSET
        else:
            cta_above_fold = self.cta_above_fold

        lcp_ms: int | None | Unset
        if isinstance(self.lcp_ms, Unset):
            lcp_ms = UNSET
        else:
            lcp_ms = self.lcp_ms

        cls_milli: int | None | Unset
        if isinstance(self.cls_milli, Unset):
            cls_milli = UNSET
        else:
            cls_milli = self.cls_milli

        google_below = self.google_below

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "checked": checked,
                "status": status,
                "ad_groups": ad_groups,
                "problems": problems,
            }
        )
        if final_url is not UNSET:
            field_dict["final_url"] = final_url
        if lang is not UNSET:
            field_dict["lang"] = lang
        if h1 is not UNSET:
            field_dict["h1"] = h1
        if cta_above_fold is not UNSET:
            field_dict["cta_above_fold"] = cta_above_fold
        if lcp_ms is not UNSET:
            field_dict["lcp_ms"] = lcp_ms
        if cls_milli is not UNSET:
            field_dict["cls_milli"] = cls_milli
        if google_below is not UNSET:
            field_dict["google_below"] = google_below

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        checked = d.pop("checked")

        status = d.pop("status")

        ad_groups = cast(list[str], d.pop("ad_groups"))

        problems = []
        _problems = d.pop("problems")
        for problems_item_data in _problems:
            problems_item = AdsLandingPageProblemsItem(problems_item_data)

            problems.append(problems_item)

        final_url = d.pop("final_url", UNSET)

        lang = d.pop("lang", UNSET)

        h1 = d.pop("h1", UNSET)

        def _parse_cta_above_fold(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        cta_above_fold = _parse_cta_above_fold(d.pop("cta_above_fold", UNSET))

        def _parse_lcp_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        lcp_ms = _parse_lcp_ms(d.pop("lcp_ms", UNSET))

        def _parse_cls_milli(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cls_milli = _parse_cls_milli(d.pop("cls_milli", UNSET))

        google_below = d.pop("google_below", UNSET)

        ads_landing_page = cls(
            url=url,
            checked=checked,
            status=status,
            ad_groups=ad_groups,
            problems=problems,
            final_url=final_url,
            lang=lang,
            h1=h1,
            cta_above_fold=cta_above_fold,
            lcp_ms=lcp_ms,
            cls_milli=cls_milli,
            google_below=google_below,
        )

        ads_landing_page.additional_properties = d
        return ads_landing_page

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
