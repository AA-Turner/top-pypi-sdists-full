from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.adoption_definitions_states import AdoptionDefinitionsStates


T = TypeVar("T", bound="AdoptionDefinitions")


@_attrs_define
class AdoptionDefinitions:
    """The rules the numbers were produced by, served WITH the numbers. A percentage whose definition lives in a wiki is
    one that gets quoted without it, and "active" is exactly the word two readers will assume differently.

        Attributes:
            window_days (int):
            active_min_days (int):
            tried_max_events (int):
            states (AdoptionDefinitionsStates): State key → the sentence defining it.
    """

    window_days: int
    active_min_days: int
    tried_max_events: int
    states: AdoptionDefinitionsStates
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window_days = self.window_days

        active_min_days = self.active_min_days

        tried_max_events = self.tried_max_events

        states = self.states.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window_days": window_days,
                "active_min_days": active_min_days,
                "tried_max_events": tried_max_events,
                "states": states,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.adoption_definitions_states import AdoptionDefinitionsStates  # noqa: PLC0415

        d = dict(src_dict)
        window_days = d.pop("window_days")

        active_min_days = d.pop("active_min_days")

        tried_max_events = d.pop("tried_max_events")

        states = AdoptionDefinitionsStates.from_dict(d.pop("states"))

        adoption_definitions = cls(
            window_days=window_days,
            active_min_days=active_min_days,
            tried_max_events=tried_max_events,
            states=states,
        )

        adoption_definitions.additional_properties = d
        return adoption_definitions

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
