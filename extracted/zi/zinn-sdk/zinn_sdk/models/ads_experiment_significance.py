from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsExperimentSignificance")


@_attrs_define
class AdsExperimentSignificance:
    """PUSHTESTS (za-16) — results per click before the test against during it, a pooled two-proportion z-test. Integers
    only: `p_x10000` is p × 10 000, rates are × 10 000.

        Attributes:
            confidence_pct (int):
            p_x10000 (int):
            significant (bool):
            before_rate_x10000 (int):
            after_rate_x10000 (int):
    """

    confidence_pct: int
    p_x10000: int
    significant: bool
    before_rate_x10000: int
    after_rate_x10000: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        confidence_pct = self.confidence_pct

        p_x10000 = self.p_x10000

        significant = self.significant

        before_rate_x10000 = self.before_rate_x10000

        after_rate_x10000 = self.after_rate_x10000

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "confidence_pct": confidence_pct,
                "p_x10000": p_x10000,
                "significant": significant,
                "before_rate_x10000": before_rate_x10000,
                "after_rate_x10000": after_rate_x10000,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confidence_pct = d.pop("confidence_pct")

        p_x10000 = d.pop("p_x10000")

        significant = d.pop("significant")

        before_rate_x10000 = d.pop("before_rate_x10000")

        after_rate_x10000 = d.pop("after_rate_x10000")

        ads_experiment_significance = cls(
            confidence_pct=confidence_pct,
            p_x10000=p_x10000,
            significant=significant,
            before_rate_x10000=before_rate_x10000,
            after_rate_x10000=after_rate_x10000,
        )

        ads_experiment_significance.additional_properties = d
        return ads_experiment_significance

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
