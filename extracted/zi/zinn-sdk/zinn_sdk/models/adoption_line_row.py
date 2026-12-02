from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdoptionLineRow")


@_attrs_define
class AdoptionLineRow:
    """
    Attributes:
        line (str): `ProductLine.code`.
        active (int):
        dormant (int):
        tried_once (int):
        never (int):
        used_ever (int):
        population (int):
        rate (None | str): Decimal string (`"0.3333"`), never a float, so no rounding happens on the way to a screen.
            `null` when the line has no organisations to divide by — which is not the same fact as 0% and must not render as
            one.
        active_rate (None | str):
    """

    line: str
    active: int
    dormant: int
    tried_once: int
    never: int
    used_ever: int
    population: int
    rate: None | str
    active_rate: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        line = self.line

        active = self.active

        dormant = self.dormant

        tried_once = self.tried_once

        never = self.never

        used_ever = self.used_ever

        population = self.population

        rate: None | str
        rate = self.rate

        active_rate: None | str
        active_rate = self.active_rate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line": line,
                "active": active,
                "dormant": dormant,
                "tried_once": tried_once,
                "never": never,
                "used_ever": used_ever,
                "population": population,
                "rate": rate,
                "active_rate": active_rate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        line = d.pop("line")

        active = d.pop("active")

        dormant = d.pop("dormant")

        tried_once = d.pop("tried_once")

        never = d.pop("never")

        used_ever = d.pop("used_ever")

        population = d.pop("population")

        def _parse_rate(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        rate = _parse_rate(d.pop("rate"))

        def _parse_active_rate(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        active_rate = _parse_active_rate(d.pop("active_rate"))

        adoption_line_row = cls(
            line=line,
            active=active,
            dormant=dormant,
            tried_once=tried_once,
            never=never,
            used_ever=used_ever,
            population=population,
            rate=rate,
            active_rate=active_rate,
        )

        adoption_line_row.additional_properties = d
        return adoption_line_row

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
