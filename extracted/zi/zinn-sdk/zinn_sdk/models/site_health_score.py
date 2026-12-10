from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_health_score_facts_item import SiteHealthScoreFactsItem


T = TypeVar("T", bound="SiteHealthScore")


@_attrs_define
class SiteHealthScore:
    """
    Attributes:
        site_id (UUID):
        score (int | None): Null when no fact was measured.
        facts (list[SiteHealthScoreFactsItem]):
    """

    site_id: UUID
    score: int | None
    facts: list[SiteHealthScoreFactsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        score: int | None
        score = self.score

        facts = []
        for facts_item_data in self.facts:
            facts_item = facts_item_data.to_dict()
            facts.append(facts_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "score": score,
                "facts": facts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_health_score_facts_item import SiteHealthScoreFactsItem  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        def _parse_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score = _parse_score(d.pop("score"))

        facts = []
        _facts = d.pop("facts")
        for facts_item_data in _facts:
            facts_item = SiteHealthScoreFactsItem.from_dict(facts_item_data)

            facts.append(facts_item)

        site_health_score = cls(
            site_id=site_id,
            score=score,
            facts=facts,
        )

        site_health_score.additional_properties = d
        return site_health_score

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
