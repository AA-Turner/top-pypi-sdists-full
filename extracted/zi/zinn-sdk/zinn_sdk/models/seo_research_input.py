from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoResearchInput")


@_attrs_define
class SeoResearchInput:
    """
    Attributes:
        seed (str | Unset): `keywords` only: suggestions around this phrase.
        page_url (str | Unset): `keywords` only: one page of the site.
        location (str | Unset): The market the question is asked in, in the customer's own words — "Germany", "de" —
            exactly as `TrackedKeyword.location`. Blank is the default market. A market that cannot be resolved is never
            guessed: the run uses the default market and the audit summary's `market.resolved` is `false`, so a screen can
            say which market the numbers are from.
        language (str | Unset): The results language for `location` ("de"). Blank is the default.
        competitor (str | Unset): `gap` only: one rival domain. The run then also reads the phrases that domain ranks
            for and stores, as the audit summary's `gap`, the ones the site does not rank for (`keywords`: `keyword`,
            `position`, `search_volume`, `url`), with `compared`, `own_checked`, `their_checked` and `own_complete`.
            `own_complete: false` means the site ranks for more phrases than one report reads, so a listed phrase is "not
            among its strongest", not proven absent; `compared: false` means a list could not be read and NO gap is
            reported. With the default provider the comparison is EXACT (P5-056): one read compares both domains' complete
            rankings, so `exact: true`, `own_complete: true`, `total` counts every gap phrase and each row adds
            `keyword_difficulty`, `keyword_difficulty_type` (easy, medium or hard; null without a score), `cpc_minor`,
            `traffic` and `intent`. Not a domain, or the site itself, is refused `422` before anything is spent. The rival
            adds that one read to the run's measured cost.
        related (bool | Unset): `keywords` only (P5-058): also list the searches shown as related to the phrase, two
            steps out, tagged `related`. Its own add-on, charged once at `SeoAccount.related_keywords_price_micros` (the
            same price `getVisibilityRunPrice` names as `related_keywords_micros` for the dashboard), from credit, only when
            the results come back. Default: False.
    """

    seed: str | Unset = UNSET
    page_url: str | Unset = UNSET
    location: str | Unset = UNSET
    language: str | Unset = UNSET
    competitor: str | Unset = UNSET
    related: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        seed = self.seed

        page_url = self.page_url

        location = self.location

        language = self.language

        competitor = self.competitor

        related = self.related

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if seed is not UNSET:
            field_dict["seed"] = seed
        if page_url is not UNSET:
            field_dict["page_url"] = page_url
        if location is not UNSET:
            field_dict["location"] = location
        if language is not UNSET:
            field_dict["language"] = language
        if competitor is not UNSET:
            field_dict["competitor"] = competitor
        if related is not UNSET:
            field_dict["related"] = related

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        seed = d.pop("seed", UNSET)

        page_url = d.pop("page_url", UNSET)

        location = d.pop("location", UNSET)

        language = d.pop("language", UNSET)

        competitor = d.pop("competitor", UNSET)

        related = d.pop("related", UNSET)

        seo_research_input = cls(
            seed=seed,
            page_url=page_url,
            location=location,
            language=language,
            competitor=competitor,
            related=related,
        )

        seo_research_input.additional_properties = d
        return seo_research_input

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
