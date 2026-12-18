from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_listening_source import SocialListeningSource


T = TypeVar("T", bound="SocialListeningQuery")


@_attrs_define
class SocialListeningQuery:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        terms (str):
        paused (bool):
        sources (list[SocialListeningSource]):
        hits (int | None | Unset):
    """

    id: UUID
    org_id: UUID
    name: str
    terms: str
    paused: bool
    sources: list[SocialListeningSource]
    hits: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        terms = self.terms

        paused = self.paused

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        hits: int | None | Unset
        if isinstance(self.hits, Unset):
            hits = UNSET
        else:
            hits = self.hits

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "orgId": org_id,
                "name": name,
                "terms": terms,
                "paused": paused,
                "sources": sources,
            }
        )
        if hits is not UNSET:
            field_dict["hits"] = hits

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_listening_source import SocialListeningSource  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("orgId"))

        name = d.pop("name")

        terms = d.pop("terms")

        paused = d.pop("paused")

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = SocialListeningSource.from_dict(sources_item_data)

            sources.append(sources_item)

        def _parse_hits(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        hits = _parse_hits(d.pop("hits", UNSET))

        social_listening_query = cls(
            id=id,
            org_id=org_id,
            name=name,
            terms=terms,
            paused=paused,
            sources=sources,
            hits=hits,
        )

        social_listening_query.additional_properties = d
        return social_listening_query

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
