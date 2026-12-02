from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_rsa_test import AdsRsaTest
    from ..models.ads_rsa_test_settings import AdsRsaTestSettings


T = TypeVar("T", bound="ListAdsRsaTestsResponse200")


@_attrs_define
class ListAdsRsaTestsResponse200:
    """
    Attributes:
        supported (bool):
        platform (str):
        settings (AdsRsaTestSettings): RSATEST (za-197) — a connection's RSA A/B test settings (stored, or the
            Recommended).
        recommended (AdsRsaTestSettings): RSATEST (za-197) — a connection's RSA A/B test settings (stored, or the
            Recommended).
        tests (list[AdsRsaTest]):
    """

    supported: bool
    platform: str
    settings: AdsRsaTestSettings
    recommended: AdsRsaTestSettings
    tests: list[AdsRsaTest]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        platform = self.platform

        settings = self.settings.to_dict()

        recommended = self.recommended.to_dict()

        tests = []
        for tests_item_data in self.tests:
            tests_item = tests_item_data.to_dict()
            tests.append(tests_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "supported": supported,
                "platform": platform,
                "settings": settings,
                "recommended": recommended,
                "tests": tests,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_rsa_test import AdsRsaTest  # noqa: PLC0415
        from ..models.ads_rsa_test_settings import AdsRsaTestSettings  # noqa: PLC0415

        d = dict(src_dict)
        supported = d.pop("supported")

        platform = d.pop("platform")

        settings = AdsRsaTestSettings.from_dict(d.pop("settings"))

        recommended = AdsRsaTestSettings.from_dict(d.pop("recommended"))

        tests = []
        _tests = d.pop("tests")
        for tests_item_data in _tests:
            tests_item = AdsRsaTest.from_dict(tests_item_data)

            tests.append(tests_item)

        list_ads_rsa_tests_response_200 = cls(
            supported=supported,
            platform=platform,
            settings=settings,
            recommended=recommended,
            tests=tests,
        )

        list_ads_rsa_tests_response_200.additional_properties = d
        return list_ads_rsa_tests_response_200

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
