from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.brand_serp_result_sentiment import BrandSerpResultSentiment
from ..types import UNSET, Unset

T = TypeVar("T", bound="BrandSerpResult")


@_attrs_define
class BrandSerpResult:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        term (str): The brand search it appeared for.
        position (int): Where it sat on page 1 when last seen (1-10).
        url (str):
        sentiment (BrandSerpResultSentiment): How it reads for the brand. `unclassified` means it has not been read yet
            (the reader was unavailable) — never treat it as neutral; it is read again on the next check.
        baseline (bool): Already on page 1 at the search's first check — shown, never alerted on.
        domain (str | Unset):
        title (str | Unset):
        snippet (str | Unset):
        reason (str | Unset): The reader's one-line reason
        first_seen_at (datetime.datetime | None | Unset):
        last_seen_at (datetime.datetime | None | Unset):
    """

    id: UUID
    term: str
    position: int
    url: str
    sentiment: BrandSerpResultSentiment
    baseline: bool
    domain: str | Unset = UNSET
    title: str | Unset = UNSET
    snippet: str | Unset = UNSET
    reason: str | Unset = UNSET
    first_seen_at: datetime.datetime | None | Unset = UNSET
    last_seen_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        term = self.term

        position = self.position

        url = self.url

        sentiment = self.sentiment.value

        baseline = self.baseline

        domain = self.domain

        title = self.title

        snippet = self.snippet

        reason = self.reason

        first_seen_at: None | str | Unset
        if isinstance(self.first_seen_at, Unset):
            first_seen_at = UNSET
        elif isinstance(self.first_seen_at, datetime.datetime):
            first_seen_at = self.first_seen_at.isoformat()
        else:
            first_seen_at = self.first_seen_at

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "term": term,
                "position": position,
                "url": url,
                "sentiment": sentiment,
                "baseline": baseline,
            }
        )
        if domain is not UNSET:
            field_dict["domain"] = domain
        if title is not UNSET:
            field_dict["title"] = title
        if snippet is not UNSET:
            field_dict["snippet"] = snippet
        if reason is not UNSET:
            field_dict["reason"] = reason
        if first_seen_at is not UNSET:
            field_dict["first_seen_at"] = first_seen_at
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        term = d.pop("term")

        position = d.pop("position")

        url = d.pop("url")

        sentiment = BrandSerpResultSentiment(d.pop("sentiment"))

        baseline = d.pop("baseline")

        domain = d.pop("domain", UNSET)

        title = d.pop("title", UNSET)

        snippet = d.pop("snippet", UNSET)

        reason = d.pop("reason", UNSET)

        def _parse_first_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_seen_at = _parse_first_seen_at(d.pop("first_seen_at", UNSET))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        brand_serp_result = cls(
            id=id,
            term=term,
            position=position,
            url=url,
            sentiment=sentiment,
            baseline=baseline,
            domain=domain,
            title=title,
            snippet=snippet,
            reason=reason,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
        )

        brand_serp_result.additional_properties = d
        return brand_serp_result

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
