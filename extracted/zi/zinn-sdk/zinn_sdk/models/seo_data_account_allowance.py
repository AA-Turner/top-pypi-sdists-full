from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoDataAccountAllowance")


@_attrs_define
class SeoDataAccountAllowance:
    """What the vendor last reported for free, read at `checked_at`.

    Attributes:
        plan (str | Unset):
        units_left (int | None | Unset):
        units_limit (int | None | Unset):
        resets_at (datetime.datetime | None | Unset):
    """

    plan: str | Unset = UNSET
    units_left: int | None | Unset = UNSET
    units_limit: int | None | Unset = UNSET
    resets_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan = self.plan

        units_left: int | None | Unset
        if isinstance(self.units_left, Unset):
            units_left = UNSET
        else:
            units_left = self.units_left

        units_limit: int | None | Unset
        if isinstance(self.units_limit, Unset):
            units_limit = UNSET
        else:
            units_limit = self.units_limit

        resets_at: None | str | Unset
        if isinstance(self.resets_at, Unset):
            resets_at = UNSET
        elif isinstance(self.resets_at, datetime.datetime):
            resets_at = self.resets_at.isoformat()
        else:
            resets_at = self.resets_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if plan is not UNSET:
            field_dict["plan"] = plan
        if units_left is not UNSET:
            field_dict["units_left"] = units_left
        if units_limit is not UNSET:
            field_dict["units_limit"] = units_limit
        if resets_at is not UNSET:
            field_dict["resets_at"] = resets_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan = d.pop("plan", UNSET)

        def _parse_units_left(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        units_left = _parse_units_left(d.pop("units_left", UNSET))

        def _parse_units_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        units_limit = _parse_units_limit(d.pop("units_limit", UNSET))

        def _parse_resets_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resets_at_type_0 = datetime.datetime.fromisoformat(data)

                return resets_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resets_at = _parse_resets_at(d.pop("resets_at", UNSET))

        seo_data_account_allowance = cls(
            plan=plan,
            units_left=units_left,
            units_limit=units_limit,
            resets_at=resets_at,
        )

        seo_data_account_allowance.additional_properties = d
        return seo_data_account_allowance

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
