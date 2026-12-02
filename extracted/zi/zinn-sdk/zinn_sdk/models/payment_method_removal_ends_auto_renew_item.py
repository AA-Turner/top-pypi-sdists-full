from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PaymentMethodRemovalEndsAutoRenewItem")


@_attrs_define
class PaymentMethodRemovalEndsAutoRenewItem:
    """
    Attributes:
        subscription_id (UUID):
        plan_name (str):
        renews_on (datetime.datetime):
    """

    subscription_id: UUID
    plan_name: str
    renews_on: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription_id = str(self.subscription_id)

        plan_name = self.plan_name

        renews_on = self.renews_on.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "plan_name": plan_name,
                "renews_on": renews_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        plan_name = d.pop("plan_name")

        renews_on = datetime.datetime.fromisoformat(d.pop("renews_on"))

        payment_method_removal_ends_auto_renew_item = cls(
            subscription_id=subscription_id,
            plan_name=plan_name,
            renews_on=renews_on,
        )

        payment_method_removal_ends_auto_renew_item.additional_properties = d
        return payment_method_removal_ends_auto_renew_item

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
