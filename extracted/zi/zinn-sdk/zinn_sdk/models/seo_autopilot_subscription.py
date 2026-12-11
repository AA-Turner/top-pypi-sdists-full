from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_subscription_plan import SeoAutopilotSubscriptionPlan

T = TypeVar("T", bound="SeoAutopilotSubscription")


@_attrs_define
class SeoAutopilotSubscription:
    """
    Attributes:
        brand_id (UUID):
        purchase_id (None | UUID): The add-on purchase that pays for this brand's plan (DAY-1118).
        plan (SeoAutopilotSubscriptionPlan):
        active (bool):
        monthly_budget_minor (int):
        currency (str):
        switch_to (None | str): The adult / gambling variant code this standard link plan should switch to at its
            renewal, because the brand is adult or gambling; null when no switch is due.
    """

    brand_id: UUID
    purchase_id: None | UUID
    plan: SeoAutopilotSubscriptionPlan
    active: bool
    monthly_budget_minor: int
    currency: str
    switch_to: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brand_id = str(self.brand_id)

        purchase_id: None | str
        if isinstance(self.purchase_id, UUID):
            purchase_id = str(self.purchase_id)
        else:
            purchase_id = self.purchase_id

        plan = self.plan.value

        active = self.active

        monthly_budget_minor = self.monthly_budget_minor

        currency = self.currency

        switch_to: None | str
        switch_to = self.switch_to

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand_id": brand_id,
                "purchase_id": purchase_id,
                "plan": plan,
                "active": active,
                "monthly_budget_minor": monthly_budget_minor,
                "currency": currency,
                "switch_to": switch_to,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brand_id = UUID(d.pop("brand_id"))

        def _parse_purchase_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purchase_id_type_0 = UUID(data)

                return purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        purchase_id = _parse_purchase_id(d.pop("purchase_id"))

        plan = SeoAutopilotSubscriptionPlan(d.pop("plan"))

        active = d.pop("active")

        monthly_budget_minor = d.pop("monthly_budget_minor")

        currency = d.pop("currency")

        def _parse_switch_to(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        switch_to = _parse_switch_to(d.pop("switch_to"))

        seo_autopilot_subscription = cls(
            brand_id=brand_id,
            purchase_id=purchase_id,
            plan=plan,
            active=active,
            monthly_budget_minor=monthly_budget_minor,
            currency=currency,
            switch_to=switch_to,
        )

        seo_autopilot_subscription.additional_properties = d
        return seo_autopilot_subscription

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
