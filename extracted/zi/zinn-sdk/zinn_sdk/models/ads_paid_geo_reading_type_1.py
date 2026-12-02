from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_paid_geo_reading_type_1_state import AdsPaidGeoReadingType1State
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_paid_geo_reading_type_1_account import AdsPaidGeoReadingType1Account
    from ..models.ads_paid_geo_reading_type_1_countries_item import AdsPaidGeoReadingType1CountriesItem
    from ..models.ads_paid_geo_reading_type_1_devices_item import AdsPaidGeoReadingType1DevicesItem


T = TypeVar("T", bound="AdsPaidGeoReadingType1")


@_attrs_define
class AdsPaidGeoReadingType1:
    """
    Attributes:
        state (AdsPaidGeoReadingType1State):
        day (datetime.date):
        window_days (int):
        currency (str):
        account (AdsPaidGeoReadingType1Account):
        countries (list[AdsPaidGeoReadingType1CountriesItem]):
        devices (list[AdsPaidGeoReadingType1DevicesItem]):
        sale_actions (int | Unset): Conversion actions counted as a sale.
    """

    state: AdsPaidGeoReadingType1State
    day: datetime.date
    window_days: int
    currency: str
    account: AdsPaidGeoReadingType1Account
    countries: list[AdsPaidGeoReadingType1CountriesItem]
    devices: list[AdsPaidGeoReadingType1DevicesItem]
    sale_actions: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        day = self.day.isoformat()

        window_days = self.window_days

        currency = self.currency

        account = self.account.to_dict()

        countries = []
        for countries_item_data in self.countries:
            countries_item = countries_item_data.to_dict()
            countries.append(countries_item)

        devices = []
        for devices_item_data in self.devices:
            devices_item = devices_item_data.to_dict()
            devices.append(devices_item)

        sale_actions = self.sale_actions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "day": day,
                "window_days": window_days,
                "currency": currency,
                "account": account,
                "countries": countries,
                "devices": devices,
            }
        )
        if sale_actions is not UNSET:
            field_dict["sale_actions"] = sale_actions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_paid_geo_reading_type_1_account import AdsPaidGeoReadingType1Account  # noqa: PLC0415
        from ..models.ads_paid_geo_reading_type_1_countries_item import AdsPaidGeoReadingType1CountriesItem  # noqa: PLC0415
        from ..models.ads_paid_geo_reading_type_1_devices_item import AdsPaidGeoReadingType1DevicesItem  # noqa: PLC0415

        d = dict(src_dict)
        state = AdsPaidGeoReadingType1State(d.pop("state"))

        day = datetime.date.fromisoformat(d.pop("day"))

        window_days = d.pop("window_days")

        currency = d.pop("currency")

        account = AdsPaidGeoReadingType1Account.from_dict(d.pop("account"))

        countries = []
        _countries = d.pop("countries")
        for countries_item_data in _countries:
            countries_item = AdsPaidGeoReadingType1CountriesItem.from_dict(countries_item_data)

            countries.append(countries_item)

        devices = []
        _devices = d.pop("devices")
        for devices_item_data in _devices:
            devices_item = AdsPaidGeoReadingType1DevicesItem.from_dict(devices_item_data)

            devices.append(devices_item)

        sale_actions = d.pop("sale_actions", UNSET)

        ads_paid_geo_reading_type_1 = cls(
            state=state,
            day=day,
            window_days=window_days,
            currency=currency,
            account=account,
            countries=countries,
            devices=devices,
            sale_actions=sale_actions,
        )

        ads_paid_geo_reading_type_1.additional_properties = d
        return ads_paid_geo_reading_type_1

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
