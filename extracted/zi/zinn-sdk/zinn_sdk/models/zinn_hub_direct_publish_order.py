from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_hub_direct_publish_order_state import ZinnHubDirectPublishOrderState
from ..types import UNSET, Unset

T = TypeVar("T", bound="ZinnHubDirectPublishOrder")


@_attrs_define
class ZinnHubDirectPublishOrder:
    """
    Attributes:
        order_id (str):
        state (ZinnHubDirectPublishOrderState):
        held (str): Why a draft order has not been sent yet; empty when not held.
        live_url (str): The published post, once live.
        sent_at (datetime.datetime | None):
        delivered_at (datetime.datetime | None):
        created_at (datetime.datetime):
        test (bool | Unset): True for an order on the seam-TEST publisher (`publisher_uid`
            7e570000-5ea4-4000-8000-000000000001): no vendor is contacted and no money moves; it reads `sent` at once and
            `live` two minutes later on its test page.
    """

    order_id: str
    state: ZinnHubDirectPublishOrderState
    held: str
    live_url: str
    sent_at: datetime.datetime | None
    delivered_at: datetime.datetime | None
    created_at: datetime.datetime
    test: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = self.order_id

        state = self.state.value

        held = self.held

        live_url = self.live_url

        sent_at: None | str
        if isinstance(self.sent_at, datetime.datetime):
            sent_at = self.sent_at.isoformat()
        else:
            sent_at = self.sent_at

        delivered_at: None | str
        if isinstance(self.delivered_at, datetime.datetime):
            delivered_at = self.delivered_at.isoformat()
        else:
            delivered_at = self.delivered_at

        created_at = self.created_at.isoformat()

        test = self.test

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "state": state,
                "held": held,
                "live_url": live_url,
                "sent_at": sent_at,
                "delivered_at": delivered_at,
                "created_at": created_at,
            }
        )
        if test is not UNSET:
            field_dict["test"] = test

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order_id = d.pop("order_id")

        state = ZinnHubDirectPublishOrderState(d.pop("state"))

        held = d.pop("held")

        live_url = d.pop("live_url")

        def _parse_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        sent_at = _parse_sent_at(d.pop("sent_at"))

        def _parse_delivered_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        delivered_at = _parse_delivered_at(d.pop("delivered_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        test = d.pop("test", UNSET)

        zinn_hub_direct_publish_order = cls(
            order_id=order_id,
            state=state,
            held=held,
            live_url=live_url,
            sent_at=sent_at,
            delivered_at=delivered_at,
            created_at=created_at,
            test=test,
        )

        zinn_hub_direct_publish_order.additional_properties = d
        return zinn_hub_direct_publish_order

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
