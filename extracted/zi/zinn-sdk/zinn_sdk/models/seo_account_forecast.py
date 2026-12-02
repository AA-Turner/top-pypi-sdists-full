from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAccountForecast")


@_attrs_define
class SeoAccountForecast:
    """
    Attributes:
        spend_micros (int): Scheduled pay-per-use work over the window.
        balance_micros (int):
        days (int):
        runs_out_on (datetime.date | None):
        short (bool): The window's work costs more than the balance.
        currency (str):
    """

    spend_micros: int
    balance_micros: int
    days: int
    runs_out_on: datetime.date | None
    short: bool
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        spend_micros = self.spend_micros

        balance_micros = self.balance_micros

        days = self.days

        runs_out_on: None | str
        if isinstance(self.runs_out_on, datetime.date):
            runs_out_on = self.runs_out_on.isoformat()
        else:
            runs_out_on = self.runs_out_on

        short = self.short

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "spend_micros": spend_micros,
                "balance_micros": balance_micros,
                "days": days,
                "runs_out_on": runs_out_on,
                "short": short,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        spend_micros = d.pop("spend_micros")

        balance_micros = d.pop("balance_micros")

        days = d.pop("days")

        def _parse_runs_out_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                runs_out_on_type_0 = datetime.date.fromisoformat(data)

                return runs_out_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        runs_out_on = _parse_runs_out_on(d.pop("runs_out_on"))

        short = d.pop("short")

        currency = d.pop("currency")

        seo_account_forecast = cls(
            spend_micros=spend_micros,
            balance_micros=balance_micros,
            days=days,
            runs_out_on=runs_out_on,
            short=short,
            currency=currency,
        )

        seo_account_forecast.additional_properties = d
        return seo_account_forecast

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
