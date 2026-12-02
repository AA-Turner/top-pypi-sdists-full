from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="HostingFinderOptions")


@_attrs_define
class HostingFinderOptions:
    """
    Attributes:
        cms (list[str]): Application keys our own fleet can install or an active line's policy allows, plus `static` and
            `none`. Enumerated from the estate so the form cannot ask a question the platform has no answer to.
        purpose (list[str]):
        product_lines (list[str]):
    """

    cms: list[str]
    purpose: list[str]
    product_lines: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cms = self.cms

        purpose = self.purpose

        product_lines = self.product_lines

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cms": cms,
                "purpose": purpose,
                "product_lines": product_lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cms = cast(list[str], d.pop("cms"))

        purpose = cast(list[str], d.pop("purpose"))

        product_lines = cast(list[str], d.pop("product_lines"))

        hosting_finder_options = cls(
            cms=cms,
            purpose=purpose,
            product_lines=product_lines,
        )

        hosting_finder_options.additional_properties = d
        return hosting_finder_options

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
