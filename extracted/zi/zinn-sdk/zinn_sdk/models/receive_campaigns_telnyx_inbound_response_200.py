from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.receive_campaigns_telnyx_inbound_response_200_delivery import (
    ReceiveCampaignsTelnyxInboundResponse200Delivery,
)
from ..models.receive_campaigns_telnyx_inbound_response_200_handled import (
    ReceiveCampaignsTelnyxInboundResponse200Handled,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="ReceiveCampaignsTelnyxInboundResponse200")


@_attrs_define
class ReceiveCampaignsTelnyxInboundResponse200:
    """
    Attributes:
        ok (bool):
        handled (ReceiveCampaignsTelnyxInboundResponse200Handled):
        orgs (int | Unset):
        delivery (ReceiveCampaignsTelnyxInboundResponse200Delivery | Unset):
    """

    ok: bool
    handled: ReceiveCampaignsTelnyxInboundResponse200Handled
    orgs: int | Unset = UNSET
    delivery: ReceiveCampaignsTelnyxInboundResponse200Delivery | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        handled = self.handled.value

        orgs = self.orgs

        delivery: str | Unset = UNSET
        if not isinstance(self.delivery, Unset):
            delivery = self.delivery.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "handled": handled,
            }
        )
        if orgs is not UNSET:
            field_dict["orgs"] = orgs
        if delivery is not UNSET:
            field_dict["delivery"] = delivery

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        handled = ReceiveCampaignsTelnyxInboundResponse200Handled(d.pop("handled"))

        orgs = d.pop("orgs", UNSET)

        _delivery = d.pop("delivery", UNSET)
        delivery: ReceiveCampaignsTelnyxInboundResponse200Delivery | Unset
        if isinstance(_delivery, Unset):
            delivery = UNSET
        else:
            delivery = ReceiveCampaignsTelnyxInboundResponse200Delivery(_delivery)

        receive_campaigns_telnyx_inbound_response_200 = cls(
            ok=ok,
            handled=handled,
            orgs=orgs,
            delivery=delivery,
        )

        receive_campaigns_telnyx_inbound_response_200.additional_properties = d
        return receive_campaigns_telnyx_inbound_response_200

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
