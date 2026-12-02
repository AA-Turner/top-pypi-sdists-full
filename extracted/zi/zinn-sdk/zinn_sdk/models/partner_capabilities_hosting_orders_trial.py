from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_capabilities_hosting_orders_trial_plans_item import (
        PartnerCapabilitiesHostingOrdersTrialPlansItem,
    )


T = TypeVar("T", bound="PartnerCapabilitiesHostingOrdersTrial")


@_attrs_define
class PartnerCapabilitiesHostingOrdersTrial:
    """The card-free trial on `createPartnerHostingOrder` (`trial: true`). Every value is derived.

    Attributes:
        served (bool): `true` exactly while the engine accepts `trial: true` AND the expiry sweep that ends a trial is
            switched on — a trial is never offered while nothing would end it. Open your trial choice on this.
        refusal_codes (list[str]):
        reminder_days_before_end (int): How many days before `ends_at` the customer is e-mailed.
        cancel (bool): Whether `cancelPartnerTrial` is served. Derived from the mounted route, never typed.
        cancel_refusal_codes (list[str]): Every `details[0].code` a trial cancel can be refused with.
        plans (list[PartnerCapabilitiesHostingOrdersTrialPlansItem]): Every plan with a trial on offer, and its length.
    """

    served: bool
    refusal_codes: list[str]
    reminder_days_before_end: int
    cancel: bool
    cancel_refusal_codes: list[str]
    plans: list[PartnerCapabilitiesHostingOrdersTrialPlansItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        served = self.served

        refusal_codes = self.refusal_codes

        reminder_days_before_end = self.reminder_days_before_end

        cancel = self.cancel

        cancel_refusal_codes = self.cancel_refusal_codes

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "served": served,
                "refusal_codes": refusal_codes,
                "reminder_days_before_end": reminder_days_before_end,
                "cancel": cancel,
                "cancel_refusal_codes": cancel_refusal_codes,
                "plans": plans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_capabilities_hosting_orders_trial_plans_item import (
            PartnerCapabilitiesHostingOrdersTrialPlansItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        served = d.pop("served")

        refusal_codes = cast(list[str], d.pop("refusal_codes"))

        reminder_days_before_end = d.pop("reminder_days_before_end")

        cancel = d.pop("cancel")

        cancel_refusal_codes = cast(list[str], d.pop("cancel_refusal_codes"))

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = PartnerCapabilitiesHostingOrdersTrialPlansItem.from_dict(plans_item_data)

            plans.append(plans_item)

        partner_capabilities_hosting_orders_trial = cls(
            served=served,
            refusal_codes=refusal_codes,
            reminder_days_before_end=reminder_days_before_end,
            cancel=cancel,
            cancel_refusal_codes=cancel_refusal_codes,
            plans=plans,
        )

        partner_capabilities_hosting_orders_trial.additional_properties = d
        return partner_capabilities_hosting_orders_trial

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
