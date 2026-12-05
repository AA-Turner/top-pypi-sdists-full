from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.line_trial_state import LineTrialState
from ..types import UNSET, Unset

T = TypeVar("T", bound="LineTrial")


@_attrs_define
class LineTrial:
    """One hosting product line's card-free trial, as this account sees it. `state`: `available` (never trialled, no plan
    on it — "Try it free"), `active` (running now), `used` (had it: ended, converted, cancelled or switched away from),
    `subscribed` (the account has a plan on it, so its trial would add nothing).

        Attributes:
            product_line (str):
            template_code (str): `TrialTemplate.code` (the `data-zinn-trial-cta` marker).
            plan_code (str): The plan a trial of this line starts on.
            duration_days (int):
            max_sites (int):
            state (LineTrialState):
            trial_id (None | UUID):
            ends_at (datetime.datetime | None):
            requires_card (bool | Unset): True when this trial starts only with a verified card on file (the card is NOT
                charged; the dashboard then shows its card step, `POST /v1/payment-methods`, first). ⚖️ 2026-11-20 (NOCARD,
                DAY-0508): NO hosting trial sets it any more. Developer Hosting (`dev_14day`) and the Zeabur app trial
                (`zeabur_apps_30day`) are `false` since migration `billing/0131`: the trial starts with no card, the customer
                pays before it ends by any method, and a card is optional (automatic renewal only). The abuse limits of those
                trials are unchanged. The field stays for a future template. Default: False.
            ended_unpaid (bool | Unset): TRIALUPGRADE (2026-12-03). True when `state` is `used` because this account's trial
                on the line ENDED UNPAID (it expired and was never converted) and the account has no plan on the line. The
                customer's next step is choosing a plan for the line (or the one-time extension, `GET /v1/trials/winback`):
                every screen that shows such a line offers that, never a dead end. False for a converted, cancelled or switched
                trial.
    """

    product_line: str
    template_code: str
    plan_code: str
    duration_days: int
    max_sites: int
    state: LineTrialState
    trial_id: None | UUID
    ends_at: datetime.datetime | None
    requires_card: bool | Unset = False
    ended_unpaid: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_line = self.product_line

        template_code = self.template_code

        plan_code = self.plan_code

        duration_days = self.duration_days

        max_sites = self.max_sites

        state = self.state.value

        trial_id: None | str
        if isinstance(self.trial_id, UUID):
            trial_id = str(self.trial_id)
        else:
            trial_id = self.trial_id

        ends_at: None | str
        if isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        requires_card = self.requires_card

        ended_unpaid = self.ended_unpaid

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_line": product_line,
                "template_code": template_code,
                "plan_code": plan_code,
                "duration_days": duration_days,
                "max_sites": max_sites,
                "state": state,
                "trial_id": trial_id,
                "ends_at": ends_at,
            }
        )
        if requires_card is not UNSET:
            field_dict["requires_card"] = requires_card
        if ended_unpaid is not UNSET:
            field_dict["ended_unpaid"] = ended_unpaid

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_line = d.pop("product_line")

        template_code = d.pop("template_code")

        plan_code = d.pop("plan_code")

        duration_days = d.pop("duration_days")

        max_sites = d.pop("max_sites")

        state = LineTrialState(d.pop("state"))

        def _parse_trial_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_id_type_0 = UUID(data)

                return trial_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        trial_id = _parse_trial_id(d.pop("trial_id"))

        def _parse_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        requires_card = d.pop("requires_card", UNSET)

        ended_unpaid = d.pop("ended_unpaid", UNSET)

        line_trial = cls(
            product_line=product_line,
            template_code=template_code,
            plan_code=plan_code,
            duration_days=duration_days,
            max_sites=max_sites,
            state=state,
            trial_id=trial_id,
            ends_at=ends_at,
            requires_card=requires_card,
            ended_unpaid=ended_unpaid,
        )

        line_trial.additional_properties = d
        return line_trial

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
