from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencySeoOverviewSummaryCreditsForecast")


@_attrs_define
class AgencySeoOverviewSummaryCreditsForecast:
    """
    Attributes:
        spend_micros (int | Unset):
        balance_micros (int | Unset):
        days (int | Unset):
        runs_out_on (datetime.date | None | Unset):
        short (bool | Unset):
        currency (str | Unset):
    """

    spend_micros: int | Unset = UNSET
    balance_micros: int | Unset = UNSET
    days: int | Unset = UNSET
    runs_out_on: datetime.date | None | Unset = UNSET
    short: bool | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        spend_micros = self.spend_micros

        balance_micros = self.balance_micros

        days = self.days

        runs_out_on: None | str | Unset
        if isinstance(self.runs_out_on, Unset):
            runs_out_on = UNSET
        elif isinstance(self.runs_out_on, datetime.date):
            runs_out_on = self.runs_out_on.isoformat()
        else:
            runs_out_on = self.runs_out_on

        short = self.short

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if spend_micros is not UNSET:
            field_dict["spend_micros"] = spend_micros
        if balance_micros is not UNSET:
            field_dict["balance_micros"] = balance_micros
        if days is not UNSET:
            field_dict["days"] = days
        if runs_out_on is not UNSET:
            field_dict["runs_out_on"] = runs_out_on
        if short is not UNSET:
            field_dict["short"] = short
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        spend_micros = d.pop("spend_micros", UNSET)

        balance_micros = d.pop("balance_micros", UNSET)

        days = d.pop("days", UNSET)

        def _parse_runs_out_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                runs_out_on_type_0 = datetime.date.fromisoformat(data)

                return runs_out_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        runs_out_on = _parse_runs_out_on(d.pop("runs_out_on", UNSET))

        short = d.pop("short", UNSET)

        currency = d.pop("currency", UNSET)

        agency_seo_overview_summary_credits_forecast = cls(
            spend_micros=spend_micros,
            balance_micros=balance_micros,
            days=days,
            runs_out_on=runs_out_on,
            short=short,
            currency=currency,
        )

        agency_seo_overview_summary_credits_forecast.additional_properties = d
        return agency_seo_overview_summary_credits_forecast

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
