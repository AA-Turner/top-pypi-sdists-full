from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_rsa_test_settings_rsa_test_metric import AdsRsaTestSettingsRsaTestMetric

T = TypeVar("T", bound="AdsRsaTestSettings")


@_attrs_define
class AdsRsaTestSettings:
    """RSATEST (za-197) — a connection's RSA A/B test settings (stored, or the Recommended).

    Attributes:
        rsa_tests (bool):
        rsa_test_confidence_pct (int):
        rsa_test_min_impressions (int):
        rsa_test_min_clicks (int):
        rsa_test_min_days (int):
        rsa_test_metric (AdsRsaTestSettingsRsaTestMetric):
    """

    rsa_tests: bool
    rsa_test_confidence_pct: int
    rsa_test_min_impressions: int
    rsa_test_min_clicks: int
    rsa_test_min_days: int
    rsa_test_metric: AdsRsaTestSettingsRsaTestMetric
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rsa_tests = self.rsa_tests

        rsa_test_confidence_pct = self.rsa_test_confidence_pct

        rsa_test_min_impressions = self.rsa_test_min_impressions

        rsa_test_min_clicks = self.rsa_test_min_clicks

        rsa_test_min_days = self.rsa_test_min_days

        rsa_test_metric = self.rsa_test_metric.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rsa_tests": rsa_tests,
                "rsa_test_confidence_pct": rsa_test_confidence_pct,
                "rsa_test_min_impressions": rsa_test_min_impressions,
                "rsa_test_min_clicks": rsa_test_min_clicks,
                "rsa_test_min_days": rsa_test_min_days,
                "rsa_test_metric": rsa_test_metric,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rsa_tests = d.pop("rsa_tests")

        rsa_test_confidence_pct = d.pop("rsa_test_confidence_pct")

        rsa_test_min_impressions = d.pop("rsa_test_min_impressions")

        rsa_test_min_clicks = d.pop("rsa_test_min_clicks")

        rsa_test_min_days = d.pop("rsa_test_min_days")

        rsa_test_metric = AdsRsaTestSettingsRsaTestMetric(d.pop("rsa_test_metric"))

        ads_rsa_test_settings = cls(
            rsa_tests=rsa_tests,
            rsa_test_confidence_pct=rsa_test_confidence_pct,
            rsa_test_min_impressions=rsa_test_min_impressions,
            rsa_test_min_clicks=rsa_test_min_clicks,
            rsa_test_min_days=rsa_test_min_days,
            rsa_test_metric=rsa_test_metric,
        )

        ads_rsa_test_settings.additional_properties = d
        return ads_rsa_test_settings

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
