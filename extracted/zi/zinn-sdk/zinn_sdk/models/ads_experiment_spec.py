from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsExperimentSpec")


@_attrs_define
class AdsExperimentSpec:
    """A dated budget test (za-193). Closed ranges; anything outside is refused.

    Attributes:
        name (str):
        campaign_ids (list[str]):
        change_pct (int): Budget step in percent; not 0.
        days (int | Unset):  Default: 14.
    """

    name: str
    campaign_ids: list[str]
    change_pct: int
    days: int | Unset = 14
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        campaign_ids = self.campaign_ids

        change_pct = self.change_pct

        days = self.days

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "campaign_ids": campaign_ids,
                "change_pct": change_pct,
            }
        )
        if days is not UNSET:
            field_dict["days"] = days

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        campaign_ids = cast(list[str], d.pop("campaign_ids"))

        change_pct = d.pop("change_pct")

        days = d.pop("days", UNSET)

        ads_experiment_spec = cls(
            name=name,
            campaign_ids=campaign_ids,
            change_pct=change_pct,
            days=days,
        )

        ads_experiment_spec.additional_properties = d
        return ads_experiment_spec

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
