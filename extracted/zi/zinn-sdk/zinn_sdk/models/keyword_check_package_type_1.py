from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="KeywordCheckPackageType1")


@_attrs_define
class KeywordCheckPackageType1:
    """
    Attributes:
        code (str):
        name (str):
        monthly_minor (int | None): The monthly list price in minor units of `currency`, read from the catalogue row
            (the plan's current version); null when no sellable row exists, and the page then shows no package.
        currency (str):
        max_keywords (int):
        casino (bool):
    """

    code: str
    name: str
    monthly_minor: int | None
    currency: str
    max_keywords: int
    casino: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        monthly_minor: int | None
        monthly_minor = self.monthly_minor

        currency = self.currency

        max_keywords = self.max_keywords

        casino = self.casino

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "monthly_minor": monthly_minor,
                "currency": currency,
                "max_keywords": max_keywords,
                "casino": casino,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        def _parse_monthly_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_minor = _parse_monthly_minor(d.pop("monthly_minor"))

        currency = d.pop("currency")

        max_keywords = d.pop("max_keywords")

        casino = d.pop("casino")

        keyword_check_package_type_1 = cls(
            code=code,
            name=name,
            monthly_minor=monthly_minor,
            currency=currency,
            max_keywords=max_keywords,
            casino=casino,
        )

        keyword_check_package_type_1.additional_properties = d
        return keyword_check_package_type_1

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
