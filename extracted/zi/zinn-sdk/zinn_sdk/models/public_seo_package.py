from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PublicSeoPackage")


@_attrs_define
class PublicSeoPackage:
    """
    Attributes:
        code (str): The plan code (e.g. `seo_starter`, `seo_starter_casino`).
        casino (bool): The casino and iGaming price tier of the same package.
        points (int): Keyword points held (an easy keyword is 1, medium 2, hard 4).
        max_keywords (int): The most keywords the package holds, whatever their points.
        monthly_minor (int): The monthly list price, in minor units.
        hosted_monthly_minor (int): The monthly price when the site is hosted with us, in minor units.
        upfront_months (int): How many months one upfront payment covers.
        upfront_minor (int): One upfront payment for a site not hosted with us, in minor units.
        upfront_hosted_minor (int): One upfront payment for a site hosted with us, in minor units.
    """

    code: str
    casino: bool
    points: int
    max_keywords: int
    monthly_minor: int
    hosted_monthly_minor: int
    upfront_months: int
    upfront_minor: int
    upfront_hosted_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        casino = self.casino

        points = self.points

        max_keywords = self.max_keywords

        monthly_minor = self.monthly_minor

        hosted_monthly_minor = self.hosted_monthly_minor

        upfront_months = self.upfront_months

        upfront_minor = self.upfront_minor

        upfront_hosted_minor = self.upfront_hosted_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "casino": casino,
                "points": points,
                "max_keywords": max_keywords,
                "monthly_minor": monthly_minor,
                "hosted_monthly_minor": hosted_monthly_minor,
                "upfront_months": upfront_months,
                "upfront_minor": upfront_minor,
                "upfront_hosted_minor": upfront_hosted_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        casino = d.pop("casino")

        points = d.pop("points")

        max_keywords = d.pop("max_keywords")

        monthly_minor = d.pop("monthly_minor")

        hosted_monthly_minor = d.pop("hosted_monthly_minor")

        upfront_months = d.pop("upfront_months")

        upfront_minor = d.pop("upfront_minor")

        upfront_hosted_minor = d.pop("upfront_hosted_minor")

        public_seo_package = cls(
            code=code,
            casino=casino,
            points=points,
            max_keywords=max_keywords,
            monthly_minor=monthly_minor,
            hosted_monthly_minor=hosted_monthly_minor,
            upfront_months=upfront_months,
            upfront_minor=upfront_minor,
            upfront_hosted_minor=upfront_hosted_minor,
        )

        public_seo_package.additional_properties = d
        return public_seo_package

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
