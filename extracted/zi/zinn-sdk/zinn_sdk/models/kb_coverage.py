from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="KbCoverage")


@_attrs_define
class KbCoverage:
    """⭐ Counted with the same predicate the public reader serves on, not from rows that exist. A dashboard counting rows
    reports coverage the reader does not deliver — which is the 537,214-row failure of `docs/72` restated as a
    percentage.

        Attributes:
            served (int): Locales a visitor can actually read this article in today.
            pending (int): Locales with translation rows that are not yet servable.
            total (int): ⛔ The locales the pipeline **targets** for an English source, sent by the engine rather than
                assumed by the caller — a console hardcoding "of 58" goes on saying it the day we sell in 59, and a denominator
                a screen invents is a claim it cannot verify (§2.24).
    """

    served: int
    pending: int
    total: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        served = self.served

        pending = self.pending

        total = self.total

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "served": served,
                "pending": pending,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        served = d.pop("served")

        pending = d.pop("pending")

        total = d.pop("total")

        kb_coverage = cls(
            served=served,
            pending=pending,
            total=total,
        )

        kb_coverage.additional_properties = d
        return kb_coverage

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
