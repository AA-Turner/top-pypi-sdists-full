from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressSiteHealthCounts")


@_attrs_define
class SiteWordPressSiteHealthCounts:
    """
    Attributes:
        critical (int):
        recommended (int):
        good (int):
    """

    critical: int
    recommended: int
    good: int

    def to_dict(self) -> dict[str, Any]:
        critical = self.critical

        recommended = self.recommended

        good = self.good

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "critical": critical,
                "recommended": recommended,
                "good": good,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        critical = d.pop("critical")

        recommended = d.pop("recommended")

        good = d.pop("good")

        site_word_press_site_health_counts = cls(
            critical=critical,
            recommended=recommended,
            good=good,
        )

        return site_word_press_site_health_counts
