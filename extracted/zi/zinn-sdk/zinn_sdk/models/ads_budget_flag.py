from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_budget_flag_quality_signal import AdsBudgetFlagQualitySignal
from ..models.ads_budget_flag_state import AdsBudgetFlagState

T = TypeVar("T", bound="AdsBudgetFlag")


@_attrs_define
class AdsBudgetFlag:
    """za-142 — one campaign its budget holds back while it converts at or below the account's cost per conversion. Money
    is in micros of `currency` (the ad account's).

        Attributes:
            id (UUID):
            connection_id (UUID):
            campaign_id (str):
            campaign (str):
            state (AdsBudgetFlagState): `raised` automatically · `suggested` (a pending change: the one click approves it) ·
                `ceiling` (the spend ceiling stops the raise) · `recent` (its budget changed in the last 7 days) · `flagged`
                (budget raises off for it) · `held` (an automatic raise waits: no sale yet, the ROAS target or unreliable
                tracking) · `quality` (za-157: the campaign turns fewer sign-ups into activations, or paying customers, than the
                account average — no automatic raise and no suggestion; see `quality_*`).
            currency (str):
            budget_micros (int):
            raise_to_micros (int):
            lost_budget (float): Share of impressions lost to budget (7 days).
            cpa_micros (int):
            account_cpa_micros (int):
            quality_signal (AdsBudgetFlagQualitySignal): za-157 (docs/1006 §74) — what the quality gate on automatic raises
                judged on: `activation` (stage-2 signals per sign-up), `paid` once the account has paid data, or empty while no
                stage-2 data exists yet (the gate is open and never holds).
            quality_rate (float): The campaign's `quality_signal` signals per sign-up (7 days, 0-1+).
            quality_account_rate (float): The account average of the same rate; a raise needs `quality_rate` ≥ it.
            zinn_built (bool): za-111 — Zinn® Ads built this campaign, so it is raised by itself while the autopilot and
                `budget_raise_built` are on (inside the ceiling and every guard); the customer's own campaigns get the one-click
                suggestion.
            change_id (None | UUID):
            change_status (None | str):
            change_error (None | str): AUTO3b — why the raise was not sent when `change_status` is `refused` (the code
                leads: `ceiling`, `ceilingCurrency`, `killed`, `paused`, `standing: …`). A refusal by the spend ceiling moves
                the flag to `ceiling` at once; any other refusal to `flagged`, so the one click is offered again once the cause
                is fixed.
            first_seen_at (datetime.datetime):
            last_seen_at (datetime.datetime):
    """

    id: UUID
    connection_id: UUID
    campaign_id: str
    campaign: str
    state: AdsBudgetFlagState
    currency: str
    budget_micros: int
    raise_to_micros: int
    lost_budget: float
    cpa_micros: int
    account_cpa_micros: int
    quality_signal: AdsBudgetFlagQualitySignal
    quality_rate: float
    quality_account_rate: float
    zinn_built: bool
    change_id: None | UUID
    change_status: None | str
    change_error: None | str
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        campaign_id = self.campaign_id

        campaign = self.campaign

        state = self.state.value

        currency = self.currency

        budget_micros = self.budget_micros

        raise_to_micros = self.raise_to_micros

        lost_budget = self.lost_budget

        cpa_micros = self.cpa_micros

        account_cpa_micros = self.account_cpa_micros

        quality_signal = self.quality_signal.value

        quality_rate = self.quality_rate

        quality_account_rate = self.quality_account_rate

        zinn_built = self.zinn_built

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        change_status: None | str
        change_status = self.change_status

        change_error: None | str
        change_error = self.change_error

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "campaign_id": campaign_id,
                "campaign": campaign,
                "state": state,
                "currency": currency,
                "budget_micros": budget_micros,
                "raise_to_micros": raise_to_micros,
                "lost_budget": lost_budget,
                "cpa_micros": cpa_micros,
                "account_cpa_micros": account_cpa_micros,
                "quality_signal": quality_signal,
                "quality_rate": quality_rate,
                "quality_account_rate": quality_account_rate,
                "zinn_built": zinn_built,
                "change_id": change_id,
                "change_status": change_status,
                "change_error": change_error,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        state = AdsBudgetFlagState(d.pop("state"))

        currency = d.pop("currency")

        budget_micros = d.pop("budget_micros")

        raise_to_micros = d.pop("raise_to_micros")

        lost_budget = d.pop("lost_budget")

        cpa_micros = d.pop("cpa_micros")

        account_cpa_micros = d.pop("account_cpa_micros")

        quality_signal = AdsBudgetFlagQualitySignal(d.pop("quality_signal"))

        quality_rate = d.pop("quality_rate")

        quality_account_rate = d.pop("quality_account_rate")

        zinn_built = d.pop("zinn_built")

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        def _parse_change_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        change_status = _parse_change_status(d.pop("change_status"))

        def _parse_change_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        change_error = _parse_change_error(d.pop("change_error"))

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        ads_budget_flag = cls(
            id=id,
            connection_id=connection_id,
            campaign_id=campaign_id,
            campaign=campaign,
            state=state,
            currency=currency,
            budget_micros=budget_micros,
            raise_to_micros=raise_to_micros,
            lost_budget=lost_budget,
            cpa_micros=cpa_micros,
            account_cpa_micros=account_cpa_micros,
            quality_signal=quality_signal,
            quality_rate=quality_rate,
            quality_account_rate=quality_account_rate,
            zinn_built=zinn_built,
            change_id=change_id,
            change_status=change_status,
            change_error=change_error,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
        )

        ads_budget_flag.additional_properties = d
        return ads_budget_flag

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
