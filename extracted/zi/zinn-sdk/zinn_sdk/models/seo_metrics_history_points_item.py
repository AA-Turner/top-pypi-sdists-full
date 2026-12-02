from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoMetricsHistoryPointsItem")


@_attrs_define
class SeoMetricsHistoryPointsItem:
    """
    Attributes:
        measured_at (datetime.datetime):
        not_in_index (bool):
        trust_flow (int | None | Unset):
        citation_flow (int | None | Unset):
        referring_domains (int | None | Unset):
        external_backlinks (int | None | Unset):
    """

    measured_at: datetime.datetime
    not_in_index: bool
    trust_flow: int | None | Unset = UNSET
    citation_flow: int | None | Unset = UNSET
    referring_domains: int | None | Unset = UNSET
    external_backlinks: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        measured_at = self.measured_at.isoformat()

        not_in_index = self.not_in_index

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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "measured_at": measured_at,
                "not_in_index": not_in_index,
            }
        )
        if trust_flow is not UNSET:
            field_dict["trust_flow"] = trust_flow
        if citation_flow is not UNSET:
            field_dict["citation_flow"] = citation_flow
        if referring_domains is not UNSET:
            field_dict["referring_domains"] = referring_domains
        if external_backlinks is not UNSET:
            field_dict["external_backlinks"] = external_backlinks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        measured_at = datetime.datetime.fromisoformat(d.pop("measured_at"))

        not_in_index = d.pop("not_in_index")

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

        seo_metrics_history_points_item = cls(
            measured_at=measured_at,
            not_in_index=not_in_index,
            trust_flow=trust_flow,
            citation_flow=citation_flow,
            referring_domains=referring_domains,
            external_backlinks=external_backlinks,
        )

        seo_metrics_history_points_item.additional_properties = d
        return seo_metrics_history_points_item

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
