from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.brand_mention_tone import BrandMentionTone
from ..types import UNSET, Unset

T = TypeVar("T", bound="BrandMention")


@_attrs_define
class BrandMention:
    """One public web page that mentions one of the organisation's phrases.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (str): The phrase it matched, lower-cased (the phrase's identity).
        url (str):
        tone (BrandMentionTone):
        first_seen_at (datetime.datetime): When a check first found this page. What "new" means.
        last_seen_at (datetime.datetime):
        domain (str | Unset): The site the page is on.
        title (str | Unset):
        snippet (str | Unset): A short excerpt from the page.
        language (str | Unset):
        country (str | Unset):
        domain_rank (int | None | Unset): The source domain's authority, 0-1000. `null` when unmeasured, never `0`.
        published_at (datetime.datetime | None | Unset): When the page was published. `null` when the data provider gave
            no date or a date in the future — a future date is not a date.
    """

    id: UUID
    phrase: str
    url: str
    tone: BrandMentionTone
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    domain: str | Unset = UNSET
    title: str | Unset = UNSET
    snippet: str | Unset = UNSET
    language: str | Unset = UNSET
    country: str | Unset = UNSET
    domain_rank: int | None | Unset = UNSET
    published_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        phrase = self.phrase

        url = self.url

        tone = self.tone.value

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        domain = self.domain

        title = self.title

        snippet = self.snippet

        language = self.language

        country = self.country

        domain_rank: int | None | Unset
        if isinstance(self.domain_rank, Unset):
            domain_rank = UNSET
        else:
            domain_rank = self.domain_rank

        published_at: None | str | Unset
        if isinstance(self.published_at, Unset):
            published_at = UNSET
        elif isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "phrase": phrase,
                "url": url,
                "tone": tone,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
            }
        )
        if domain is not UNSET:
            field_dict["domain"] = domain
        if title is not UNSET:
            field_dict["title"] = title
        if snippet is not UNSET:
            field_dict["snippet"] = snippet
        if language is not UNSET:
            field_dict["language"] = language
        if country is not UNSET:
            field_dict["country"] = country
        if domain_rank is not UNSET:
            field_dict["domain_rank"] = domain_rank
        if published_at is not UNSET:
            field_dict["published_at"] = published_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        phrase = d.pop("phrase")

        url = d.pop("url")

        tone = BrandMentionTone(d.pop("tone"))

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        domain = d.pop("domain", UNSET)

        title = d.pop("title", UNSET)

        snippet = d.pop("snippet", UNSET)

        language = d.pop("language", UNSET)

        country = d.pop("country", UNSET)

        def _parse_domain_rank(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        domain_rank = _parse_domain_rank(d.pop("domain_rank", UNSET))

        def _parse_published_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                published_at_type_0 = datetime.datetime.fromisoformat(data)

                return published_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        published_at = _parse_published_at(d.pop("published_at", UNSET))

        brand_mention = cls(
            id=id,
            phrase=phrase,
            url=url,
            tone=tone,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            domain=domain,
            title=title,
            snippet=snippet,
            language=language,
            country=country,
            domain_rank=domain_rank,
            published_at=published_at,
        )

        brand_mention.additional_properties = d
        return brand_mention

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
