from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_matching_page_state import AdsMatchingPageState

if TYPE_CHECKING:
    from ..models.ads_matching_page_content import AdsMatchingPageContent
    from ..models.ads_matching_page_facts_item import AdsMatchingPageFactsItem


T = TypeVar("T", bound="AdsMatchingPage")


@_attrs_define
class AdsMatchingPage:
    """One matching landing page for one ad group on a site hosted with us (za-N6, docs/1006 §94).

    Attributes:
        id (UUID):
        ad_group (str): customers/<cid>/adGroups/<id>
        ad_group_name (str):
        site_id (UUID):
        domain (str):
        slug (str):
        language (str): The site's own language; the page is written in it.
        languages (list[str]): The other languages it is translated into.
        keywords (list[str]):
        rival (str): za-109 (docs/1006.d/features/za-109-alternative-pages.md): the competitor this ad group is named
            after, from the org's competitor registry; "" for a plain matching page. A rival's page is an "alternative to
            <rival>" page: its headline names the rival in text only, and no line compares.
        rival_name (str): The rival's name as written on the page ("" for a plain page).
        facts (list[AdsMatchingPageFactsItem]): za-109: what the rival's OWN public page says, word for word, with that
            page's address and the date it was read. Empty when we do not know the rival's address (never guessed).
        content (AdsMatchingPageContent): Empty until written. Every line restates the site's own page.
        dropped (int): Lines the writer offered that the site's own pages did not back.
        state (AdsMatchingPageState):
        error (str): The last problem's code, e.g. landingNotBacked, landingNoText, landingNotServing.
        page_url (str):
        url_change_id (None | UUID):
        approved_at (datetime.datetime | None): When the page was last approved. Once set, its files may be on the site
            (a switch that was refused, a write that failed half-way), so it is unpublished, never discarded.
        published_at (datetime.datetime | None):
        updated_at (datetime.datetime):
    """

    id: UUID
    ad_group: str
    ad_group_name: str
    site_id: UUID
    domain: str
    slug: str
    language: str
    languages: list[str]
    keywords: list[str]
    rival: str
    rival_name: str
    facts: list[AdsMatchingPageFactsItem]
    content: AdsMatchingPageContent
    dropped: int
    state: AdsMatchingPageState
    error: str
    page_url: str
    url_change_id: None | UUID
    approved_at: datetime.datetime | None
    published_at: datetime.datetime | None
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        ad_group = self.ad_group

        ad_group_name = self.ad_group_name

        site_id = str(self.site_id)

        domain = self.domain

        slug = self.slug

        language = self.language

        languages = self.languages

        keywords = self.keywords

        rival = self.rival

        rival_name = self.rival_name

        facts = []
        for facts_item_data in self.facts:
            facts_item = facts_item_data.to_dict()
            facts.append(facts_item)

        content = self.content.to_dict()

        dropped = self.dropped

        state = self.state.value

        error = self.error

        page_url = self.page_url

        url_change_id: None | str
        if isinstance(self.url_change_id, UUID):
            url_change_id = str(self.url_change_id)
        else:
            url_change_id = self.url_change_id

        approved_at: None | str
        if isinstance(self.approved_at, datetime.datetime):
            approved_at = self.approved_at.isoformat()
        else:
            approved_at = self.approved_at

        published_at: None | str
        if isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "ad_group": ad_group,
                "ad_group_name": ad_group_name,
                "site_id": site_id,
                "domain": domain,
                "slug": slug,
                "language": language,
                "languages": languages,
                "keywords": keywords,
                "rival": rival,
                "rival_name": rival_name,
                "facts": facts,
                "content": content,
                "dropped": dropped,
                "state": state,
                "error": error,
                "page_url": page_url,
                "url_change_id": url_change_id,
                "approved_at": approved_at,
                "published_at": published_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_matching_page_content import AdsMatchingPageContent  # noqa: PLC0415
        from ..models.ads_matching_page_facts_item import AdsMatchingPageFactsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        ad_group = d.pop("ad_group")

        ad_group_name = d.pop("ad_group_name")

        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        slug = d.pop("slug")

        language = d.pop("language")

        languages = cast(list[str], d.pop("languages"))

        keywords = cast(list[str], d.pop("keywords"))

        rival = d.pop("rival")

        rival_name = d.pop("rival_name")

        facts = []
        _facts = d.pop("facts")
        for facts_item_data in _facts:
            facts_item = AdsMatchingPageFactsItem.from_dict(facts_item_data)

            facts.append(facts_item)

        content = AdsMatchingPageContent.from_dict(d.pop("content"))

        dropped = d.pop("dropped")

        state = AdsMatchingPageState(d.pop("state"))

        error = d.pop("error")

        page_url = d.pop("page_url")

        def _parse_url_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                url_change_id_type_0 = UUID(data)

                return url_change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        url_change_id = _parse_url_change_id(d.pop("url_change_id"))

        def _parse_approved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                approved_at_type_0 = datetime.datetime.fromisoformat(data)

                return approved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        approved_at = _parse_approved_at(d.pop("approved_at"))

        def _parse_published_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                published_at_type_0 = datetime.datetime.fromisoformat(data)

                return published_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        published_at = _parse_published_at(d.pop("published_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        ads_matching_page = cls(
            id=id,
            ad_group=ad_group,
            ad_group_name=ad_group_name,
            site_id=site_id,
            domain=domain,
            slug=slug,
            language=language,
            languages=languages,
            keywords=keywords,
            rival=rival,
            rival_name=rival_name,
            facts=facts,
            content=content,
            dropped=dropped,
            state=state,
            error=error,
            page_url=page_url,
            url_change_id=url_change_id,
            approved_at=approved_at,
            published_at=published_at,
            updated_at=updated_at,
        )

        ads_matching_page.additional_properties = d
        return ads_matching_page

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
