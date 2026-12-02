from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_bid_ladder_row import AdsBidLadderRow
    from ..models.list_ads_bid_ladder_response_200_sufficiency import ListAdsBidLadderResponse200Sufficiency


T = TypeVar("T", bound="ListAdsBidLadderResponse200")


@_attrs_define
class ListAdsBidLadderResponse200:
    """
    Attributes:
        data (list[AdsBidLadderRow]):
        freeze_days (int):
        margin (str): Our margin over the vendor minimum, as a fraction (3/2).
        focus_min_conversions (int | None | Unset): ADSFOCUS-GUARD: the customer's own floor of account conversions (30
            days, enabled primary actions) before a clicks campaign moves to Maximise conversions with no target; null =
            following `focus_min_recommended`. Set through the autopilot settings (`focus_min_conversions`).
        focus_min_recommended (int | Unset): Our recommended floor (15, the ladder's own figure for Maximise
            conversions).
        auto_bid_switch (bool | Unset): LADDERFIX: the account's toggle — false (the default) keeps every move onto a
            conversion strategy as a pending change for a person.
        sufficiency (ListAdsBidLadderResponse200Sufficiency | Unset): LADDERFIX: the data-sufficiency gate — the
            campaign's own primary conversions in 30 days a move onto each conversion strategy needs (config, 15 by
            default).
    """

    data: list[AdsBidLadderRow]
    freeze_days: int
    margin: str
    focus_min_conversions: int | None | Unset = UNSET
    focus_min_recommended: int | Unset = UNSET
    auto_bid_switch: bool | Unset = UNSET
    sufficiency: ListAdsBidLadderResponse200Sufficiency | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        freeze_days = self.freeze_days

        margin = self.margin

        focus_min_conversions: int | None | Unset
        if isinstance(self.focus_min_conversions, Unset):
            focus_min_conversions = UNSET
        else:
            focus_min_conversions = self.focus_min_conversions

        focus_min_recommended = self.focus_min_recommended

        auto_bid_switch = self.auto_bid_switch

        sufficiency: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sufficiency, Unset):
            sufficiency = self.sufficiency.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "freeze_days": freeze_days,
                "margin": margin,
            }
        )
        if focus_min_conversions is not UNSET:
            field_dict["focus_min_conversions"] = focus_min_conversions
        if focus_min_recommended is not UNSET:
            field_dict["focus_min_recommended"] = focus_min_recommended
        if auto_bid_switch is not UNSET:
            field_dict["auto_bid_switch"] = auto_bid_switch
        if sufficiency is not UNSET:
            field_dict["sufficiency"] = sufficiency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_bid_ladder_row import AdsBidLadderRow  # noqa: PLC0415
        from ..models.list_ads_bid_ladder_response_200_sufficiency import ListAdsBidLadderResponse200Sufficiency  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsBidLadderRow.from_dict(data_item_data)

            data.append(data_item)

        freeze_days = d.pop("freeze_days")

        margin = d.pop("margin")

        def _parse_focus_min_conversions(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        focus_min_conversions = _parse_focus_min_conversions(d.pop("focus_min_conversions", UNSET))

        focus_min_recommended = d.pop("focus_min_recommended", UNSET)

        auto_bid_switch = d.pop("auto_bid_switch", UNSET)

        _sufficiency = d.pop("sufficiency", UNSET)
        sufficiency: ListAdsBidLadderResponse200Sufficiency | Unset
        if isinstance(_sufficiency, Unset):
            sufficiency = UNSET
        else:
            sufficiency = ListAdsBidLadderResponse200Sufficiency.from_dict(_sufficiency)

        list_ads_bid_ladder_response_200 = cls(
            data=data,
            freeze_days=freeze_days,
            margin=margin,
            focus_min_conversions=focus_min_conversions,
            focus_min_recommended=focus_min_recommended,
            auto_bid_switch=auto_bid_switch,
            sufficiency=sufficiency,
        )

        list_ads_bid_ladder_response_200.additional_properties = d
        return list_ads_bid_ladder_response_200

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
