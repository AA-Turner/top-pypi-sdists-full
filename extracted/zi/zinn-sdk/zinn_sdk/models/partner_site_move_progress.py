from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_site_move_progress_unit_type_1 import PartnerSiteMoveProgressUnitType1
from ..models.partner_site_move_progress_unit_type_2_type_1 import PartnerSiteMoveProgressUnitType2Type1
from ..models.partner_site_move_progress_unit_type_3_type_1 import PartnerSiteMoveProgressUnitType3Type1

T = TypeVar("T", bound="PartnerSiteMoveProgress")


@_attrs_define
class PartnerSiteMoveProgress:
    """Measured on the hosting box while it applies the archive. `null` means not known yet — never zero.

    Attributes:
        percent (int | None):
        done (int | None):
        total (int | None):
        unit (None | PartnerSiteMoveProgressUnitType1 | PartnerSiteMoveProgressUnitType2Type1 |
            PartnerSiteMoveProgressUnitType3Type1):
    """

    percent: int | None
    done: int | None
    total: int | None
    unit: (
        None
        | PartnerSiteMoveProgressUnitType1
        | PartnerSiteMoveProgressUnitType2Type1
        | PartnerSiteMoveProgressUnitType3Type1
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        percent: int | None
        percent = self.percent

        done: int | None
        done = self.done

        total: int | None
        total = self.total

        unit: None | str
        if isinstance(self.unit, PartnerSiteMoveProgressUnitType1):
            unit = self.unit.value
        elif isinstance(self.unit, PartnerSiteMoveProgressUnitType2Type1):
            unit = self.unit.value
        elif isinstance(self.unit, PartnerSiteMoveProgressUnitType3Type1):
            unit = self.unit.value
        else:
            unit = self.unit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "percent": percent,
                "done": done,
                "total": total,
                "unit": unit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_percent(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        percent = _parse_percent(d.pop("percent"))

        def _parse_done(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        done = _parse_done(d.pop("done"))

        def _parse_total(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        total = _parse_total(d.pop("total"))

        def _parse_unit(
            data: object,
        ) -> (
            None
            | PartnerSiteMoveProgressUnitType1
            | PartnerSiteMoveProgressUnitType2Type1
            | PartnerSiteMoveProgressUnitType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unit_type_1 = PartnerSiteMoveProgressUnitType1(data)

                return unit_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unit_type_2_type_1 = PartnerSiteMoveProgressUnitType2Type1(data)

                return unit_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unit_type_3_type_1 = PartnerSiteMoveProgressUnitType3Type1(data)

                return unit_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | PartnerSiteMoveProgressUnitType1
                | PartnerSiteMoveProgressUnitType2Type1
                | PartnerSiteMoveProgressUnitType3Type1,
                data,
            )

        unit = _parse_unit(d.pop("unit"))

        partner_site_move_progress = cls(
            percent=percent,
            done=done,
            total=total,
            unit=unit,
        )

        partner_site_move_progress.additional_properties = d
        return partner_site_move_progress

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
