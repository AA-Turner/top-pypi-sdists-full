from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetAdsScorecardResponse200Totals")


@_attrs_define
class GetAdsScorecardResponse200Totals:
    """
    Attributes:
        pending (int):
        better (int):
        same (int):
        worse (int):
        no_data (int):
        gone (int):
        undone (int):
        proposed (int):
    """

    pending: int
    better: int
    same: int
    worse: int
    no_data: int
    gone: int
    undone: int
    proposed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pending = self.pending

        better = self.better

        same = self.same

        worse = self.worse

        no_data = self.no_data

        gone = self.gone

        undone = self.undone

        proposed = self.proposed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pending": pending,
                "better": better,
                "same": same,
                "worse": worse,
                "no_data": no_data,
                "gone": gone,
                "undone": undone,
                "proposed": proposed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pending = d.pop("pending")

        better = d.pop("better")

        same = d.pop("same")

        worse = d.pop("worse")

        no_data = d.pop("no_data")

        gone = d.pop("gone")

        undone = d.pop("undone")

        proposed = d.pop("proposed")

        get_ads_scorecard_response_200_totals = cls(
            pending=pending,
            better=better,
            same=same,
            worse=worse,
            no_data=no_data,
            gone=gone,
            undone=undone,
            proposed=proposed,
        )

        get_ads_scorecard_response_200_totals.additional_properties = d
        return get_ads_scorecard_response_200_totals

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
