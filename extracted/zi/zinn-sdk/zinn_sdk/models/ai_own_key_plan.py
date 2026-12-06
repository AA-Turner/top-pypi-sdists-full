from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiOwnKeyPlan")


@_attrs_define
class AiOwnKeyPlan:
    """The own-AI-key fee for this account (ANS-240, owner answers A099 + A240): one plan per account, USD 10 a month or
    USD 100 a year, covering every AI feature run on the customer's own key. While `in_force` is false nobody's own key
    is refused. An account on its 30 days' notice carries `required_from`; once `own_key_allowed` is false, a call the
    own key would pay for pauses with `422 AI_OWN_KEY_PLAN` and nothing is charged.

        Attributes:
            in_force (bool): Whether the fee is launched for everybody.
            has_plan (bool): Whether the account holds the plan right now.
            required_from (datetime.datetime | None): When an account on notice must hold the plan; null when no notice
                applies.
            own_key_allowed (bool): Whether the account's own key may pay for a call right now.
            monthly_price_minor (int): The monthly price in minor units of `currency`.
            yearly_price_minor (int): The yearly price in minor units of `currency`.
            currency (str): ISO 4217 code of both prices.
            monthly_code (str): The extras code to buy the monthly plan.
            yearly_code (str): The extras code to buy the yearly plan.
    """

    in_force: bool
    has_plan: bool
    required_from: datetime.datetime | None
    own_key_allowed: bool
    monthly_price_minor: int
    yearly_price_minor: int
    currency: str
    monthly_code: str
    yearly_code: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        in_force = self.in_force

        has_plan = self.has_plan

        required_from: None | str
        if isinstance(self.required_from, datetime.datetime):
            required_from = self.required_from.isoformat()
        else:
            required_from = self.required_from

        own_key_allowed = self.own_key_allowed

        monthly_price_minor = self.monthly_price_minor

        yearly_price_minor = self.yearly_price_minor

        currency = self.currency

        monthly_code = self.monthly_code

        yearly_code = self.yearly_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "in_force": in_force,
                "has_plan": has_plan,
                "required_from": required_from,
                "own_key_allowed": own_key_allowed,
                "monthly_price_minor": monthly_price_minor,
                "yearly_price_minor": yearly_price_minor,
                "currency": currency,
                "monthly_code": monthly_code,
                "yearly_code": yearly_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        in_force = d.pop("in_force")

        has_plan = d.pop("has_plan")

        def _parse_required_from(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                required_from_type_0 = datetime.datetime.fromisoformat(data)

                return required_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        required_from = _parse_required_from(d.pop("required_from"))

        own_key_allowed = d.pop("own_key_allowed")

        monthly_price_minor = d.pop("monthly_price_minor")

        yearly_price_minor = d.pop("yearly_price_minor")

        currency = d.pop("currency")

        monthly_code = d.pop("monthly_code")

        yearly_code = d.pop("yearly_code")

        ai_own_key_plan = cls(
            in_force=in_force,
            has_plan=has_plan,
            required_from=required_from,
            own_key_allowed=own_key_allowed,
            monthly_price_minor=monthly_price_minor,
            yearly_price_minor=yearly_price_minor,
            currency=currency,
            monthly_code=monthly_code,
            yearly_code=yearly_code,
        )

        ai_own_key_plan.additional_properties = d
        return ai_own_key_plan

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
