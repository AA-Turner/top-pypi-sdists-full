from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RuntimeDetectionCoverage")


@_attrs_define
class RuntimeDetectionCoverage:
    """How much of the fleet is actually being watched — the denominator the detection list cannot supply about itself. ⛔
    Built from the fleet's component health, never derived from the detections: a box with no Falco emits none, so a
    figure computed from them would report perfect coverage precisely where there is none.

        Attributes:
            available (bool): `false` when no host reports a `falco` component yet, i.e. we cannot state coverage. ⛔ Clients
                must render that as unknown, never as "fully covered" and never as "0 uncovered".
            watched (int | Unset): Hosts where we asked and Falco is running.
            not_running (int | Unset): Hosts where **we asked and Falco is off**. ⛔ Never sum this with `unknown` — they are
                different operational facts and only one of them is a confirmed gap.
            unknown (int | Unset): Hosts where **we could not ask**. This is the reassuring reading and it is what a missing
                sudoers grant produces, so it is reported rather than folded away.
    """

    available: bool
    watched: int | Unset = UNSET
    not_running: int | Unset = UNSET
    unknown: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        watched = self.watched

        not_running = self.not_running

        unknown = self.unknown

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
            }
        )
        if watched is not UNSET:
            field_dict["watched"] = watched
        if not_running is not UNSET:
            field_dict["not_running"] = not_running
        if unknown is not UNSET:
            field_dict["unknown"] = unknown

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        watched = d.pop("watched", UNSET)

        not_running = d.pop("not_running", UNSET)

        unknown = d.pop("unknown", UNSET)

        runtime_detection_coverage = cls(
            available=available,
            watched=watched,
            not_running=not_running,
            unknown=unknown,
        )

        runtime_detection_coverage.additional_properties = d
        return runtime_detection_coverage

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
