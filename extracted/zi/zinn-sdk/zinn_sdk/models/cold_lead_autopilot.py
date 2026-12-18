from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cold_lead_autopilot_currency import ColdLeadAutopilotCurrency

if TYPE_CHECKING:
    from ..models.cold_lead_autopilot_result import ColdLeadAutopilotResult


T = TypeVar("T", bound="ColdLeadAutopilot")


@_attrs_define
class ColdLeadAutopilot:
    """
    Attributes:
        id (UUID):
        sequence_id (UUID):
        saved_search_id (UUID):
        enabled (bool):
        use_live_find (bool):
        daily_cap_minor (int): USD cents per UTC day.
        currency (ColdLeadAutopilotCurrency):
        unit_price_micros (int): One store lead, USD micros.
        live_unit_price_micros (int): One Live Find lead, USD micros.
        max_leads_per_day (int): The most store leads the cap buys in a day.
        last_run_at (datetime.datetime | None):
        next_run_at (datetime.datetime | None):
        last_result (ColdLeadAutopilotResult): The last run. `outcome`: `bought`, `done_today`, `finding` (a Live Find
            order is being found), `no_new_leads`, `not_in_good_standing`, `sequence_finished`, `no_mailbox`,
            `cap_below_price`, `search_invalid`, `wallet_short`, `credits`, `enrol_<code>` or `error`. `live_outcome` (only
            with `use_live_find`): `finding`, `bought`, `cap_spent`, `search_needs_country`, `search_invalid`,
            `failed_<kind>` or a refusal code. Counts only, never an address.
        leads_this_week (int): New leads this autopilot delivered in the last 7 days (store buys plus Live Find top-
            ups).
    """

    id: UUID
    sequence_id: UUID
    saved_search_id: UUID
    enabled: bool
    use_live_find: bool
    daily_cap_minor: int
    currency: ColdLeadAutopilotCurrency
    unit_price_micros: int
    live_unit_price_micros: int
    max_leads_per_day: int
    last_run_at: datetime.datetime | None
    next_run_at: datetime.datetime | None
    last_result: ColdLeadAutopilotResult
    leads_this_week: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        sequence_id = str(self.sequence_id)

        saved_search_id = str(self.saved_search_id)

        enabled = self.enabled

        use_live_find = self.use_live_find

        daily_cap_minor = self.daily_cap_minor

        currency = self.currency.value

        unit_price_micros = self.unit_price_micros

        live_unit_price_micros = self.live_unit_price_micros

        max_leads_per_day = self.max_leads_per_day

        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        next_run_at: None | str
        if isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        last_result = self.last_result.to_dict()

        leads_this_week = self.leads_this_week

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "sequence_id": sequence_id,
                "saved_search_id": saved_search_id,
                "enabled": enabled,
                "use_live_find": use_live_find,
                "daily_cap_minor": daily_cap_minor,
                "currency": currency,
                "unit_price_micros": unit_price_micros,
                "live_unit_price_micros": live_unit_price_micros,
                "max_leads_per_day": max_leads_per_day,
                "last_run_at": last_run_at,
                "next_run_at": next_run_at,
                "last_result": last_result,
                "leads_this_week": leads_this_week,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cold_lead_autopilot_result import ColdLeadAutopilotResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        sequence_id = UUID(d.pop("sequence_id"))

        saved_search_id = UUID(d.pop("saved_search_id"))

        enabled = d.pop("enabled")

        use_live_find = d.pop("use_live_find")

        daily_cap_minor = d.pop("daily_cap_minor")

        currency = ColdLeadAutopilotCurrency(d.pop("currency"))

        unit_price_micros = d.pop("unit_price_micros")

        live_unit_price_micros = d.pop("live_unit_price_micros")

        max_leads_per_day = d.pop("max_leads_per_day")

        def _parse_last_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at"))

        def _parse_next_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at"))

        last_result = ColdLeadAutopilotResult.from_dict(d.pop("last_result"))

        leads_this_week = d.pop("leads_this_week")

        cold_lead_autopilot = cls(
            id=id,
            sequence_id=sequence_id,
            saved_search_id=saved_search_id,
            enabled=enabled,
            use_live_find=use_live_find,
            daily_cap_minor=daily_cap_minor,
            currency=currency,
            unit_price_micros=unit_price_micros,
            live_unit_price_micros=live_unit_price_micros,
            max_leads_per_day=max_leads_per_day,
            last_run_at=last_run_at,
            next_run_at=next_run_at,
            last_result=last_result,
            leads_this_week=leads_this_week,
        )

        cold_lead_autopilot.additional_properties = d
        return cold_lead_autopilot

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
