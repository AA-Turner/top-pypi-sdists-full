from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoAuthorityMetrics")


@_attrs_define
class SeoAuthorityMetrics:
    """The figures themselves. **Every field is nullable**: `null` means the provider did not supply it, `0` means it
    supplied zero. Conflating the two would show a healthy domain as worthless.

        Attributes:
            trust_flow (int | None | Unset): How trustworthy the linking neighbourhood is.
            citation_flow (int | None | Unset): Link volume regardless of quality. Read against trust_flow, never alone.
            referring_domains (int | None | Unset): Distinct linking domains — the figure a link buyer actually judges on.
            external_backlinks (int | None | Unset): Total inbound links; inflated by site-wide links, so never shown alone.
            topical_trust_flow_topic (None | str | Unset): The provider's topical category for the domain.
            topical_trust_flow_value (int | None | Unset): Trust Flow within that topic — the number that matters for
                relevance.
            last_crawled_at (datetime.datetime | None | Unset): When the provider last saw a backlink. Separates a live
                profile from one that stopped being crawled years ago — both can show the same Trust Flow.
    """

    trust_flow: int | None | Unset = UNSET
    citation_flow: int | None | Unset = UNSET
    referring_domains: int | None | Unset = UNSET
    external_backlinks: int | None | Unset = UNSET
    topical_trust_flow_topic: None | str | Unset = UNSET
    topical_trust_flow_value: int | None | Unset = UNSET
    last_crawled_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trust_flow: int | None | Unset
        if isinstance(self.trust_flow, Unset):
            trust_flow = UNSET
        else:
            trust_flow = self.trust_flow

        citation_flow: int | None | Unset
        if isinstance(self.citation_flow, Unset):
            citation_flow = UNSET
        else:
            citation_flow = self.citation_flow

        referring_domains: int | None | Unset
        if isinstance(self.referring_domains, Unset):
            referring_domains = UNSET
        else:
            referring_domains = self.referring_domains

        external_backlinks: int | None | Unset
        if isinstance(self.external_backlinks, Unset):
            external_backlinks = UNSET
        else:
            external_backlinks = self.external_backlinks

        topical_trust_flow_topic: None | str | Unset
        if isinstance(self.topical_trust_flow_topic, Unset):
            topical_trust_flow_topic = UNSET
        else:
            topical_trust_flow_topic = self.topical_trust_flow_topic

        topical_trust_flow_value: int | None | Unset
        if isinstance(self.topical_trust_flow_value, Unset):
            topical_trust_flow_value = UNSET
        else:
            topical_trust_flow_value = self.topical_trust_flow_value

        last_crawled_at: None | str | Unset
        if isinstance(self.last_crawled_at, Unset):
            last_crawled_at = UNSET
        elif isinstance(self.last_crawled_at, datetime.datetime):
            last_crawled_at = self.last_crawled_at.isoformat()
        else:
            last_crawled_at = self.last_crawled_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if trust_flow is not UNSET:
            field_dict["trust_flow"] = trust_flow
        if citation_flow is not UNSET:
            field_dict["citation_flow"] = citation_flow
        if referring_domains is not UNSET:
            field_dict["referring_domains"] = referring_domains
        if external_backlinks is not UNSET:
            field_dict["external_backlinks"] = external_backlinks
        if topical_trust_flow_topic is not UNSET:
            field_dict["topical_trust_flow_topic"] = topical_trust_flow_topic
        if topical_trust_flow_value is not UNSET:
            field_dict["topical_trust_flow_value"] = topical_trust_flow_value
        if last_crawled_at is not UNSET:
            field_dict["last_crawled_at"] = last_crawled_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_trust_flow(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        trust_flow = _parse_trust_flow(d.pop("trust_flow", UNSET))

        def _parse_citation_flow(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        citation_flow = _parse_citation_flow(d.pop("citation_flow", UNSET))

        def _parse_referring_domains(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        referring_domains = _parse_referring_domains(d.pop("referring_domains", UNSET))

        def _parse_external_backlinks(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        external_backlinks = _parse_external_backlinks(d.pop("external_backlinks", UNSET))

        def _parse_topical_trust_flow_topic(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        topical_trust_flow_topic = _parse_topical_trust_flow_topic(d.pop("topical_trust_flow_topic", UNSET))

        def _parse_topical_trust_flow_value(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        topical_trust_flow_value = _parse_topical_trust_flow_value(d.pop("topical_trust_flow_value", UNSET))

        def _parse_last_crawled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_crawled_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_crawled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_crawled_at = _parse_last_crawled_at(d.pop("last_crawled_at", UNSET))

        seo_authority_metrics = cls(
            trust_flow=trust_flow,
            citation_flow=citation_flow,
            referring_domains=referring_domains,
            external_backlinks=external_backlinks,
            topical_trust_flow_topic=topical_trust_flow_topic,
            topical_trust_flow_value=topical_trust_flow_value,
            last_crawled_at=last_crawled_at,
        )

        seo_authority_metrics.additional_properties = d
        return seo_authority_metrics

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
