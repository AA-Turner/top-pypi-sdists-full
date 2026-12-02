from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_seasonal_planner_countries_item import AdsSeasonalPlannerCountriesItem
    from ..models.ads_seasonal_planner_plans_item import AdsSeasonalPlannerPlansItem
    from ..models.ads_seasonal_planner_settings_item import AdsSeasonalPlannerSettingsItem


T = TypeVar("T", bound="AdsSeasonalPlanner")


@_attrs_define
class AdsSeasonalPlanner:
    """The seasonal planner per country for one connection (za-N16, docs/1006 §81).

    Attributes:
        connection_id (UUID):
        currency (str): ISO 4217 of the ad account
        measured_on (datetime.date | None):
        settings (list[AdsSeasonalPlannerSettingsItem]):
        countries (list[AdsSeasonalPlannerCountriesItem]):
        plans (list[AdsSeasonalPlannerPlansItem]):
    """

    connection_id: UUID
    currency: str
    measured_on: datetime.date | None
    settings: list[AdsSeasonalPlannerSettingsItem]
    countries: list[AdsSeasonalPlannerCountriesItem]
    plans: list[AdsSeasonalPlannerPlansItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        currency = self.currency

        measured_on: None | str
        if isinstance(self.measured_on, datetime.date):
            measured_on = self.measured_on.isoformat()
        else:
            measured_on = self.measured_on

        settings = []
        for settings_item_data in self.settings:
            settings_item = settings_item_data.to_dict()
            settings.append(settings_item)

        countries = []
        for countries_item_data in self.countries:
            countries_item = countries_item_data.to_dict()
            countries.append(countries_item)

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "currency": currency,
                "measured_on": measured_on,
                "settings": settings,
                "countries": countries,
                "plans": plans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_seasonal_planner_countries_item import AdsSeasonalPlannerCountriesItem  # noqa: PLC0415
        from ..models.ads_seasonal_planner_plans_item import AdsSeasonalPlannerPlansItem  # noqa: PLC0415
        from ..models.ads_seasonal_planner_settings_item import AdsSeasonalPlannerSettingsItem  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        currency = d.pop("currency")

        def _parse_measured_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_on_type_0 = datetime.date.fromisoformat(data)

                return measured_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        measured_on = _parse_measured_on(d.pop("measured_on"))

        settings = []
        _settings = d.pop("settings")
        for settings_item_data in _settings:
            settings_item = AdsSeasonalPlannerSettingsItem.from_dict(settings_item_data)

            settings.append(settings_item)

        countries = []
        _countries = d.pop("countries")
        for countries_item_data in _countries:
            countries_item = AdsSeasonalPlannerCountriesItem.from_dict(countries_item_data)

            countries.append(countries_item)

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = AdsSeasonalPlannerPlansItem.from_dict(plans_item_data)

            plans.append(plans_item)

        ads_seasonal_planner = cls(
            connection_id=connection_id,
            currency=currency,
            measured_on=measured_on,
            settings=settings,
            countries=countries,
            plans=plans,
        )

        ads_seasonal_planner.additional_properties = d
        return ads_seasonal_planner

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
