from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_smart_bid_health_item_code import AdsSmartBidHealthItemCode
from ..models.ads_smart_bid_health_item_state import AdsSmartBidHealthItemState
from ..models.ads_smart_bid_health_item_status import AdsSmartBidHealthItemStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsSmartBidHealthItem")


@_attrs_define
class AdsSmartBidHealthItem:
    """za-329: one conversion-health check that holds a step up onto a conversion strategy. `failing`: the check found a
    problem (fix it); `unreadable`: it could not be read, which holds too (never a pass).

        Attributes:
            code (AdsSmartBidHealthItemCode):
            state (AdsSmartBidHealthItemState):
            status (AdsSmartBidHealthItemStatus): tracking only (every other check serves `""`): `gap` or `unreadable` is
                the status of a tracking check that ran and failed (state `failing`); `not_checked` means no tracking check ran
                in the last 2 days (state `unreadable`).
            network (str): dedupe: the network's name.
            category (str): duplicate_primary: the conversion category counted twice, as Google's ConversionActionCategory
                code (`PURCHASE`, `ADD_TO_CART`, ...); a client translates it and shows an unknown code as a generic word.
            actions (list[str]): free_primary / duplicate_primary / tracking_reason: the conversion actions' names.
            count (int): uploads: open upload or goal problems; tracking_reason: actions with a tracking fault.
            have (float | Unset): primary_7d (stored-figures networks): the biddable (primary) conversions the network
                counted in the 7 days.
            recorded (float | Unset): MSALLCONV, primary_7d (stored-figures networks): every conversion the network RECORDED
                in the 7 days, biddable or not (Microsoft AllConversions). Above `have`: the conversions are recorded on goals
                kept out of bidding.
    """

    code: AdsSmartBidHealthItemCode
    state: AdsSmartBidHealthItemState
    status: AdsSmartBidHealthItemStatus
    network: str
    category: str
    actions: list[str]
    count: int
    have: float | Unset = UNSET
    recorded: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        state = self.state.value

        status = self.status.value

        network = self.network

        category = self.category

        actions = self.actions

        count = self.count

        have = self.have

        recorded = self.recorded

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "state": state,
                "status": status,
                "network": network,
                "category": category,
                "actions": actions,
                "count": count,
            }
        )
        if have is not UNSET:
            field_dict["have"] = have
        if recorded is not UNSET:
            field_dict["recorded"] = recorded

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = AdsSmartBidHealthItemCode(d.pop("code"))

        state = AdsSmartBidHealthItemState(d.pop("state"))

        status = AdsSmartBidHealthItemStatus(d.pop("status"))

        network = d.pop("network")

        category = d.pop("category")

        actions = cast(list[str], d.pop("actions"))

        count = d.pop("count")

        have = d.pop("have", UNSET)

        recorded = d.pop("recorded", UNSET)

        ads_smart_bid_health_item = cls(
            code=code,
            state=state,
            status=status,
            network=network,
            category=category,
            actions=actions,
            count=count,
            have=have,
            recorded=recorded,
        )

        ads_smart_bid_health_item.additional_properties = d
        return ads_smart_bid_health_item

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
