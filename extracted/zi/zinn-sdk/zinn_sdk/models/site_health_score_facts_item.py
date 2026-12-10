from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_health_score_facts_item_key import SiteHealthScoreFactsItemKey

T = TypeVar("T", bound="SiteHealthScoreFactsItem")


@_attrs_define
class SiteHealthScoreFactsItem:
    """
    Attributes:
        key (SiteHealthScoreFactsItemKey): app is a Joomla!/Drupal site's app checks (P3-119), left out when not read.
        counted (bool): False when the fact was never measured; it is left out of the score.
        points (int):
        max_ (int):
        reason (str): Why a counted fact lost points, in the checker's own words (app only, for example a database login
            the server refused); empty otherwise.
    """

    key: SiteHealthScoreFactsItemKey
    counted: bool
    points: int
    max_: int
    reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        counted = self.counted

        points = self.points

        max_ = self.max_

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "counted": counted,
                "points": points,
                "max": max_,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = SiteHealthScoreFactsItemKey(d.pop("key"))

        counted = d.pop("counted")

        points = d.pop("points")

        max_ = d.pop("max")

        reason = d.pop("reason")

        site_health_score_facts_item = cls(
            key=key,
            counted=counted,
            points=points,
            max_=max_,
            reason=reason,
        )

        site_health_score_facts_item.additional_properties = d
        return site_health_score_facts_item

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
