from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agency_seo_overview_summary_credits_forecast import AgencySeoOverviewSummaryCreditsForecast


T = TypeVar("T", bound="AgencySeoOverviewSummaryCredits")


@_attrs_define
class AgencySeoOverviewSummaryCredits:
    """
    Attributes:
        balance_micros (int):
        is_low (bool):
        is_empty (bool):
        forecast (AgencySeoOverviewSummaryCreditsForecast):
        held_since (datetime.datetime | None):
        needed_micros (int):
    """

    balance_micros: int
    is_low: bool
    is_empty: bool
    forecast: AgencySeoOverviewSummaryCreditsForecast
    held_since: datetime.datetime | None
    needed_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        balance_micros = self.balance_micros

        is_low = self.is_low

        is_empty = self.is_empty

        forecast = self.forecast.to_dict()

        held_since: None | str
        if isinstance(self.held_since, datetime.datetime):
            held_since = self.held_since.isoformat()
        else:
            held_since = self.held_since

        needed_micros = self.needed_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "balance_micros": balance_micros,
                "is_low": is_low,
                "is_empty": is_empty,
                "forecast": forecast,
                "held_since": held_since,
                "needed_micros": needed_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_seo_overview_summary_credits_forecast import AgencySeoOverviewSummaryCreditsForecast  # noqa: PLC0415

        d = dict(src_dict)
        balance_micros = d.pop("balance_micros")

        is_low = d.pop("is_low")

        is_empty = d.pop("is_empty")

        forecast = AgencySeoOverviewSummaryCreditsForecast.from_dict(d.pop("forecast"))

        def _parse_held_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                held_since_type_0 = datetime.datetime.fromisoformat(data)

                return held_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        held_since = _parse_held_since(d.pop("held_since"))

        needed_micros = d.pop("needed_micros")

        agency_seo_overview_summary_credits = cls(
            balance_micros=balance_micros,
            is_low=is_low,
            is_empty=is_empty,
            forecast=forecast,
            held_since=held_since,
            needed_micros=needed_micros,
        )

        agency_seo_overview_summary_credits.additional_properties = d
        return agency_seo_overview_summary_credits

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
