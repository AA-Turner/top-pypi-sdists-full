from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ExperimentArm")


@_attrs_define
class ExperimentArm:
    """One arm, counted in distinct PEOPLE rather than events.

    Attributes:
        key (str): The variant name. `unassigned` is a REAL bucket — everyone measured before the experiment started,
            plus anyone whose assignment could not be read.
        exposed (int): Distinct people who reached the moment.
        converted (int): Of those
        kept (int): `exposed - converted` — the metric, and the INVERSE of the conversion event. The arm that WORKS
            produces FEWER conversions.
    """

    key: str
    exposed: int
    converted: int
    kept: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        exposed = self.exposed

        converted = self.converted

        kept = self.kept

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "exposed": exposed,
                "converted": converted,
                "kept": kept,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        exposed = d.pop("exposed")

        converted = d.pop("converted")

        kept = d.pop("kept")

        experiment_arm = cls(
            key=key,
            exposed=exposed,
            converted=converted,
            kept=kept,
        )

        experiment_arm.additional_properties = d
        return experiment_arm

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
