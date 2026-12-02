from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.billing_rail_change_rail import BillingRailChangeRail
from ..types import UNSET, Unset

T = TypeVar("T", bound="BillingRailChange")


@_attrs_define
class BillingRailChange:
    """The result of moving a subscription between recurring rails (ADR 0029).

    Attributes:
        rail (BillingRailChangeRail):
        active (bool): Whether the named rail is charging yet. `false` immediately after switching to PayPal — a client
            that rendered "you are now billed by PayPal" here would be telling the customer something that is not true and
            may never become true.
        approval_url (None | str | Unset): Where the buyer must approve the PayPal agreement. ⛔⛔ **Until they approve
            there and PayPal sends us a signed `BILLING.SUBSCRIPTION.ACTIVATED`, nothing is agreed and nothing will be
            charged.** The browser's return from this URL is an attacker-supplied claim and is never treated as approval.
        paypal_subscription_id (str | Unset):
    """

    rail: BillingRailChangeRail
    active: bool
    approval_url: None | str | Unset = UNSET
    paypal_subscription_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rail = self.rail.value

        active = self.active

        approval_url: None | str | Unset
        if isinstance(self.approval_url, Unset):
            approval_url = UNSET
        else:
            approval_url = self.approval_url

        paypal_subscription_id = self.paypal_subscription_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rail": rail,
                "active": active,
            }
        )
        if approval_url is not UNSET:
            field_dict["approval_url"] = approval_url
        if paypal_subscription_id is not UNSET:
            field_dict["paypal_subscription_id"] = paypal_subscription_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rail = BillingRailChangeRail(d.pop("rail"))

        active = d.pop("active")

        def _parse_approval_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        approval_url = _parse_approval_url(d.pop("approval_url", UNSET))

        paypal_subscription_id = d.pop("paypal_subscription_id", UNSET)

        billing_rail_change = cls(
            rail=rail,
            active=active,
            approval_url=approval_url,
            paypal_subscription_id=paypal_subscription_id,
        )

        billing_rail_change.additional_properties = d
        return billing_rail_change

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
