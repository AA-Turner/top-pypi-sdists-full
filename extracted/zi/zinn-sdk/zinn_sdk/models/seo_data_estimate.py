from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoDataEstimate")


@_attrs_define
class SeoDataEstimate:
    """
    Attributes:
        vendor (str):
        unit (str):
        domains (int):
        units_per_run (int):
        runs_per_month (int):
        units_per_month (int):
        units_left (int | None):
        credit_micros_per_run (int | None):
        credit_micros_per_month (int | None):
    """

    vendor: str
    unit: str
    domains: int
    units_per_run: int
    runs_per_month: int
    units_per_month: int
    units_left: int | None
    credit_micros_per_run: int | None
    credit_micros_per_month: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor = self.vendor

        unit = self.unit

        domains = self.domains

        units_per_run = self.units_per_run

        runs_per_month = self.runs_per_month

        units_per_month = self.units_per_month

        units_left: int | None
        units_left = self.units_left

        credit_micros_per_run: int | None
        credit_micros_per_run = self.credit_micros_per_run

        credit_micros_per_month: int | None
        credit_micros_per_month = self.credit_micros_per_month

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "unit": unit,
                "domains": domains,
                "units_per_run": units_per_run,
                "runs_per_month": runs_per_month,
                "units_per_month": units_per_month,
                "units_left": units_left,
                "credit_micros_per_run": credit_micros_per_run,
                "credit_micros_per_month": credit_micros_per_month,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vendor = d.pop("vendor")

        unit = d.pop("unit")

        domains = d.pop("domains")

        units_per_run = d.pop("units_per_run")

        runs_per_month = d.pop("runs_per_month")

        units_per_month = d.pop("units_per_month")

        def _parse_units_left(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        units_left = _parse_units_left(d.pop("units_left"))

        def _parse_credit_micros_per_run(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        credit_micros_per_run = _parse_credit_micros_per_run(d.pop("credit_micros_per_run"))

        def _parse_credit_micros_per_month(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        credit_micros_per_month = _parse_credit_micros_per_month(d.pop("credit_micros_per_month"))

        seo_data_estimate = cls(
            vendor=vendor,
            unit=unit,
            domains=domains,
            units_per_run=units_per_run,
            runs_per_month=runs_per_month,
            units_per_month=units_per_month,
            units_left=units_left,
            credit_micros_per_run=credit_micros_per_run,
            credit_micros_per_month=credit_micros_per_month,
        )

        seo_data_estimate.additional_properties = d
        return seo_data_estimate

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
