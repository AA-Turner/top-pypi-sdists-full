from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.my_seo_onboarding_input_contact_method import MySeoOnboardingInputContactMethod
from ..models.my_seo_onboarding_input_search_console import MySeoOnboardingInputSearchConsole
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.my_seo_onboarding_keyword import MySeoOnboardingKeyword


T = TypeVar("T", bound="MySeoOnboardingInput")


@_attrs_define
class MySeoOnboardingInput:
    """
    Attributes:
        website (str | Unset):
        country (str | Unset): Target country (ISO 3166-1 alpha-2).
        main_language (str | Unset): Target language (BCP 47).
        keywords (list[MySeoOnboardingKeyword] | Unset):
        site_age (str | Unset):
        earlier_seo (str | Unset):
        earlier_reports (list[str] | Unset): Links to earlier SEO reports (shared documents).
        competitors (list[str] | Unset):
        main_goal (str | Unset):
        avoid (str | Unset):
        contact_method (MySeoOnboardingInputContactMethod | Unset):
        search_console (MySeoOnboardingInputSearchConsole | Unset):
        complete (bool | Unset): Finish onboarding.
    """

    website: str | Unset = UNSET
    country: str | Unset = UNSET
    main_language: str | Unset = UNSET
    keywords: list[MySeoOnboardingKeyword] | Unset = UNSET
    site_age: str | Unset = UNSET
    earlier_seo: str | Unset = UNSET
    earlier_reports: list[str] | Unset = UNSET
    competitors: list[str] | Unset = UNSET
    main_goal: str | Unset = UNSET
    avoid: str | Unset = UNSET
    contact_method: MySeoOnboardingInputContactMethod | Unset = UNSET
    search_console: MySeoOnboardingInputSearchConsole | Unset = UNSET
    complete: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        website = self.website

        country = self.country

        main_language = self.main_language

        keywords: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.keywords, Unset):
            keywords = []
            for keywords_item_data in self.keywords:
                keywords_item = keywords_item_data.to_dict()
                keywords.append(keywords_item)

        site_age = self.site_age

        earlier_seo = self.earlier_seo

        earlier_reports: list[str] | Unset = UNSET
        if not isinstance(self.earlier_reports, Unset):
            earlier_reports = self.earlier_reports

        competitors: list[str] | Unset = UNSET
        if not isinstance(self.competitors, Unset):
            competitors = self.competitors

        main_goal = self.main_goal

        avoid = self.avoid

        contact_method: str | Unset = UNSET
        if not isinstance(self.contact_method, Unset):
            contact_method = self.contact_method.value

        search_console: str | Unset = UNSET
        if not isinstance(self.search_console, Unset):
            search_console = self.search_console.value

        complete = self.complete

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if website is not UNSET:
            field_dict["website"] = website
        if country is not UNSET:
            field_dict["country"] = country
        if main_language is not UNSET:
            field_dict["main_language"] = main_language
        if keywords is not UNSET:
            field_dict["keywords"] = keywords
        if site_age is not UNSET:
            field_dict["site_age"] = site_age
        if earlier_seo is not UNSET:
            field_dict["earlier_seo"] = earlier_seo
        if earlier_reports is not UNSET:
            field_dict["earlier_reports"] = earlier_reports
        if competitors is not UNSET:
            field_dict["competitors"] = competitors
        if main_goal is not UNSET:
            field_dict["main_goal"] = main_goal
        if avoid is not UNSET:
            field_dict["avoid"] = avoid
        if contact_method is not UNSET:
            field_dict["contact_method"] = contact_method
        if search_console is not UNSET:
            field_dict["search_console"] = search_console
        if complete is not UNSET:
            field_dict["complete"] = complete

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.my_seo_onboarding_keyword import MySeoOnboardingKeyword  # noqa: PLC0415

        d = dict(src_dict)
        website = d.pop("website", UNSET)

        country = d.pop("country", UNSET)

        main_language = d.pop("main_language", UNSET)

        _keywords = d.pop("keywords", UNSET)
        keywords: list[MySeoOnboardingKeyword] | Unset = UNSET
        if _keywords is not UNSET:
            keywords = []
            for keywords_item_data in _keywords:
                keywords_item = MySeoOnboardingKeyword.from_dict(keywords_item_data)

                keywords.append(keywords_item)

        site_age = d.pop("site_age", UNSET)

        earlier_seo = d.pop("earlier_seo", UNSET)

        earlier_reports = cast(list[str], d.pop("earlier_reports", UNSET))

        competitors = cast(list[str], d.pop("competitors", UNSET))

        main_goal = d.pop("main_goal", UNSET)

        avoid = d.pop("avoid", UNSET)

        _contact_method = d.pop("contact_method", UNSET)
        contact_method: MySeoOnboardingInputContactMethod | Unset
        if isinstance(_contact_method, Unset):
            contact_method = UNSET
        else:
            contact_method = MySeoOnboardingInputContactMethod(_contact_method)

        _search_console = d.pop("search_console", UNSET)
        search_console: MySeoOnboardingInputSearchConsole | Unset
        if isinstance(_search_console, Unset):
            search_console = UNSET
        else:
            search_console = MySeoOnboardingInputSearchConsole(_search_console)

        complete = d.pop("complete", UNSET)

        my_seo_onboarding_input = cls(
            website=website,
            country=country,
            main_language=main_language,
            keywords=keywords,
            site_age=site_age,
            earlier_seo=earlier_seo,
            earlier_reports=earlier_reports,
            competitors=competitors,
            main_goal=main_goal,
            avoid=avoid,
            contact_method=contact_method,
            search_console=search_console,
            complete=complete,
        )

        my_seo_onboarding_input.additional_properties = d
        return my_seo_onboarding_input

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
