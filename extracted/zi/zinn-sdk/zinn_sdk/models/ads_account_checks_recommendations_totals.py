from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountChecksRecommendationsTotals")


@_attrs_define
class AdsAccountChecksRecommendationsTotals:
    """
    Attributes:
        ignored (int):
        part (int):
        owner (int):
        accepted (int):
    """

    ignored: int
    part: int
    owner: int
    accepted: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ignored = self.ignored

        part = self.part

        owner = self.owner

        accepted = self.accepted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ignored": ignored,
                "part": part,
                "owner": owner,
                "accepted": accepted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ignored = d.pop("ignored")

        part = d.pop("part")

        owner = d.pop("owner")

        accepted = d.pop("accepted")

        ads_account_checks_recommendations_totals = cls(
            ignored=ignored,
            part=part,
            owner=owner,
            accepted=accepted,
        )

        ads_account_checks_recommendations_totals.additional_properties = d
        return ads_account_checks_recommendations_totals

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
