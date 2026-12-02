from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_heal_episode_actions_item_outcome import SiteHealEpisodeActionsItemOutcome
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteHealEpisodeActionsItem")


@_attrs_define
class SiteHealEpisodeActionsItem:
    """
    Attributes:
        at (datetime.datetime | Unset):
        rung (str | Unset):
        outcome (SiteHealEpisodeActionsItemOutcome | Unset):
        detail (str | Unset):
    """

    at: datetime.datetime | Unset = UNSET
    rung: str | Unset = UNSET
    outcome: SiteHealEpisodeActionsItemOutcome | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        rung = self.rung

        outcome: str | Unset = UNSET
        if not isinstance(self.outcome, Unset):
            outcome = self.outcome.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if at is not UNSET:
            field_dict["at"] = at
        if rung is not UNSET:
            field_dict["rung"] = rung
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        rung = d.pop("rung", UNSET)

        _outcome = d.pop("outcome", UNSET)
        outcome: SiteHealEpisodeActionsItemOutcome | Unset
        if isinstance(_outcome, Unset):
            outcome = UNSET
        else:
            outcome = SiteHealEpisodeActionsItemOutcome(_outcome)

        detail = d.pop("detail", UNSET)

        site_heal_episode_actions_item = cls(
            at=at,
            rung=rung,
            outcome=outcome,
            detail=detail,
        )

        site_heal_episode_actions_item.additional_properties = d
        return site_heal_episode_actions_item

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
