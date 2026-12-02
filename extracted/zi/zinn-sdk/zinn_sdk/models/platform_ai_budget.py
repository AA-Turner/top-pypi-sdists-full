from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformAiBudget")


@_attrs_define
class PlatformAiBudget:
    """What the PLATFORM's own AI work may spend today, and what is left of it. It rides on the capabilities response
    because the screen showing the ladder is the screen where somebody asks the agent a question — a budget you only
    discover by being refused is one nobody can plan around.

        Attributes:
            daily_micros (int): The whole daily ceiling, in USD micros (1 cent = 10,000).
            spent_micros (int):
            remaining_micros (int): What is left **to this screen** — the ceiling less what has been spent and less the
                paid-fulfilment reserve. Deliberately not the arithmetic remainder: showing that would promise headroom the next
                question is going to be refused for.
            fulfilment_reserve_micros (int): Held back for AI reviews customers have paid for, so a busy morning of staff
                questions cannot starve a purchase somebody has already been charged for.
            currency (str):  Example: USD.
            hourly_micros (int | Unset): The runaway brake — the most the platform may spend in any one clock hour. Clamped
                to the daily ceiling on read, so a bad stored value can never behave worse than the daily cap.
            hourly_spent_micros (int | Unset): Spent this **clock** hour, not a trailing sixty minutes. A trailing window
                would keep the brake tripped for an hour after a loop stopped, punishing the recovery as well as the fault.
            questions_remaining_estimate (int | None | Unset): Roughly how many more staff questions the remainder buys,
                computed from what questions have ACTUALLY cost on this estate. `null` until the ledger holds at least one staff
                row to average — a made-up divisor is worse than a blank.
            assistant_hourly_message_cap (int | Unset): The Ask Zinn® **abuse rate** — answers one customer organization may
                receive in one clock hour. ⛔ A count, not money, and **not the customer's ration**: Ask Zinn® is free to the
                customer and consumes no credit and no included allowance (owner ruling 2026-08-25, *"for ask zinn there should
                be no usage limit, accept for an abuse rate that is adjustable in admin"*). It bounds only what a scripted loop
                against a free endpoint can cost the platform at the model provider.

                The hourly cap is checked **before** the daily one. If the day were checked first a loop would exhaust it and
                the customer would be told "today's limit" — a true sentence naming the wrong cause, whose obvious remedy hands
                the loop a bigger budget. Example: 300.
            assistant_daily_message_cap (int | Unset): Answers one customer organization may receive per UTC day.
                Deliberately generous per the same ruling — an honest customer should never meet it. Example: 2000.
    """

    daily_micros: int
    spent_micros: int
    remaining_micros: int
    fulfilment_reserve_micros: int
    currency: str
    hourly_micros: int | Unset = UNSET
    hourly_spent_micros: int | Unset = UNSET
    questions_remaining_estimate: int | None | Unset = UNSET
    assistant_hourly_message_cap: int | Unset = UNSET
    assistant_daily_message_cap: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        daily_micros = self.daily_micros

        spent_micros = self.spent_micros

        remaining_micros = self.remaining_micros

        fulfilment_reserve_micros = self.fulfilment_reserve_micros

        currency = self.currency

        hourly_micros = self.hourly_micros

        hourly_spent_micros = self.hourly_spent_micros

        questions_remaining_estimate: int | None | Unset
        if isinstance(self.questions_remaining_estimate, Unset):
            questions_remaining_estimate = UNSET
        else:
            questions_remaining_estimate = self.questions_remaining_estimate

        assistant_hourly_message_cap = self.assistant_hourly_message_cap

        assistant_daily_message_cap = self.assistant_daily_message_cap

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "daily_micros": daily_micros,
                "spent_micros": spent_micros,
                "remaining_micros": remaining_micros,
                "fulfilment_reserve_micros": fulfilment_reserve_micros,
                "currency": currency,
            }
        )
        if hourly_micros is not UNSET:
            field_dict["hourly_micros"] = hourly_micros
        if hourly_spent_micros is not UNSET:
            field_dict["hourly_spent_micros"] = hourly_spent_micros
        if questions_remaining_estimate is not UNSET:
            field_dict["questions_remaining_estimate"] = questions_remaining_estimate
        if assistant_hourly_message_cap is not UNSET:
            field_dict["assistant_hourly_message_cap"] = assistant_hourly_message_cap
        if assistant_daily_message_cap is not UNSET:
            field_dict["assistant_daily_message_cap"] = assistant_daily_message_cap

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        daily_micros = d.pop("daily_micros")

        spent_micros = d.pop("spent_micros")

        remaining_micros = d.pop("remaining_micros")

        fulfilment_reserve_micros = d.pop("fulfilment_reserve_micros")

        currency = d.pop("currency")

        hourly_micros = d.pop("hourly_micros", UNSET)

        hourly_spent_micros = d.pop("hourly_spent_micros", UNSET)

        def _parse_questions_remaining_estimate(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        questions_remaining_estimate = _parse_questions_remaining_estimate(d.pop("questions_remaining_estimate", UNSET))

        assistant_hourly_message_cap = d.pop("assistant_hourly_message_cap", UNSET)

        assistant_daily_message_cap = d.pop("assistant_daily_message_cap", UNSET)

        platform_ai_budget = cls(
            daily_micros=daily_micros,
            spent_micros=spent_micros,
            remaining_micros=remaining_micros,
            fulfilment_reserve_micros=fulfilment_reserve_micros,
            currency=currency,
            hourly_micros=hourly_micros,
            hourly_spent_micros=hourly_spent_micros,
            questions_remaining_estimate=questions_remaining_estimate,
            assistant_hourly_message_cap=assistant_hourly_message_cap,
            assistant_daily_message_cap=assistant_daily_message_cap,
        )

        platform_ai_budget.additional_properties = d
        return platform_ai_budget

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
