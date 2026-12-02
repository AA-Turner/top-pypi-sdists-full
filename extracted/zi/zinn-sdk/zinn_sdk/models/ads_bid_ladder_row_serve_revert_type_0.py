from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsBidLadderRowServeRevertType0")


@_attrs_define
class AdsBidLadderRowServeRevertType0:
    """ADSFOCUS-GUARD: the serving watch's verdict on the last switch — impressions fell more than half for 6 consecutive
    hours against the same hours before the switch, with under 60% of the day's budget spent. `outcome` `applied` = the
    old bidding was put back at once (our own switch); `queued` = putting it back waits for a person (a switch recorded
    before the guard, or a customer whose bids are approve-first); `refused:…` / `nothing_to_put_back` = told, not
    changed.

        Attributes:
            at (datetime.datetime):
            outcome (str):
            drop_pct (int):
            now_per_hour (float):
            normal_per_hour (float):
            hours (int):
            spent_pct (int):
            change_id (None | str):
    """

    at: datetime.datetime
    outcome: str
    drop_pct: int
    now_per_hour: float
    normal_per_hour: float
    hours: int
    spent_pct: int
    change_id: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at = self.at.isoformat()

        outcome = self.outcome

        drop_pct = self.drop_pct

        now_per_hour = self.now_per_hour

        normal_per_hour = self.normal_per_hour

        hours = self.hours

        spent_pct = self.spent_pct

        change_id: None | str
        change_id = self.change_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "at": at,
                "outcome": outcome,
                "drop_pct": drop_pct,
                "now_per_hour": now_per_hour,
                "normal_per_hour": normal_per_hour,
                "hours": hours,
                "spent_pct": spent_pct,
                "change_id": change_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        at = datetime.datetime.fromisoformat(d.pop("at"))

        outcome = d.pop("outcome")

        drop_pct = d.pop("drop_pct")

        now_per_hour = d.pop("now_per_hour")

        normal_per_hour = d.pop("normal_per_hour")

        hours = d.pop("hours")

        spent_pct = d.pop("spent_pct")

        def _parse_change_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        change_id = _parse_change_id(d.pop("change_id"))

        ads_bid_ladder_row_serve_revert_type_0 = cls(
            at=at,
            outcome=outcome,
            drop_pct=drop_pct,
            now_per_hour=now_per_hour,
            normal_per_hour=normal_per_hour,
            hours=hours,
            spent_pct=spent_pct,
            change_id=change_id,
        )

        ads_bid_ladder_row_serve_revert_type_0.additional_properties = d
        return ads_bid_ladder_row_serve_revert_type_0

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
