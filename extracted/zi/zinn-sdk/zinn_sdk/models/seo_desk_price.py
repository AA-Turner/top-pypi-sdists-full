from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoDeskPrice")


@_attrs_define
class SeoDeskPrice:
    """What rank checks cost you, in micros of USD Zinn® credit, from the `rank_check` price row. `null` when no price is
    set (no report is started then). `included_with_plan` is true when your active hosting plan (hosting, agency or
    reseller/white-label, in good standing) includes the desk: a report's rank checks then cost 0
    (`report_rank_checks_micros` is 0) and `rank_check_micros` shows the list price.

        Attributes:
            rank_check_micros (int | None):
            report_rank_checks_micros (int | None):
            units (int):
            included_with_plan (bool): True only for a family account, whose desk checks are never metered. The desk is free
                for every account; every other account pays each rank check from Zinn® credit, with or without a hosting plan
                (owner 2026-12-12).
    """

    rank_check_micros: int | None
    report_rank_checks_micros: int | None
    units: int
    included_with_plan: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rank_check_micros: int | None
        rank_check_micros = self.rank_check_micros

        report_rank_checks_micros: int | None
        report_rank_checks_micros = self.report_rank_checks_micros

        units = self.units

        included_with_plan = self.included_with_plan

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rank_check_micros": rank_check_micros,
                "report_rank_checks_micros": report_rank_checks_micros,
                "units": units,
                "included_with_plan": included_with_plan,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_rank_check_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        rank_check_micros = _parse_rank_check_micros(d.pop("rank_check_micros"))

        def _parse_report_rank_checks_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        report_rank_checks_micros = _parse_report_rank_checks_micros(d.pop("report_rank_checks_micros"))

        units = d.pop("units")

        included_with_plan = d.pop("included_with_plan")

        seo_desk_price = cls(
            rank_check_micros=rank_check_micros,
            report_rank_checks_micros=report_rank_checks_micros,
            units=units,
            included_with_plan=included_with_plan,
        )

        seo_desk_price.additional_properties = d
        return seo_desk_price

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
