from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdoptionCounts")


@_attrs_define
class AdoptionCounts:
    """Organisations in each state. The four states PARTITION the population exactly: `active + dormant + tried_once +
    never == population`, and `used_ever` is the first three. A fifth silent bucket is how an adoption percentage
    quietly under-reports.

        Attributes:
            active (int): Used it on `active_min_days` or more separate days inside the window.
            dormant (int): Real past usage that has stopped. A single busy day inside the window lands here rather than in
                `active` — one burst is not a habit.
            tried_once (int): At most `tried_max_events` uses ever, and not active now. A LIFETIME judgement, so it reads
                the same at every window length — which is what makes it stable enough to act on.
            never (int):
            used_ever (int):
            population (int):
    """

    active: int
    dormant: int
    tried_once: int
    never: int
    used_ever: int
    population: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        active = self.active

        dormant = self.dormant

        tried_once = self.tried_once

        never = self.never

        used_ever = self.used_ever

        population = self.population

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "active": active,
                "dormant": dormant,
                "tried_once": tried_once,
                "never": never,
                "used_ever": used_ever,
                "population": population,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        active = d.pop("active")

        dormant = d.pop("dormant")

        tried_once = d.pop("tried_once")

        never = d.pop("never")

        used_ever = d.pop("used_ever")

        population = d.pop("population")

        adoption_counts = cls(
            active=active,
            dormant=dormant,
            tried_once=tried_once,
            never=never,
            used_ever=used_ever,
            population=population,
        )

        adoption_counts.additional_properties = d
        return adoption_counts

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
