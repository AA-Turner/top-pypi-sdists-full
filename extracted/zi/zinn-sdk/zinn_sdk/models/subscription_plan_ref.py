from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SubscriptionPlanRef")


@_attrs_define
class SubscriptionPlanRef:
    """The pinned plan version a subscription was sold (a purchase-time snapshot).

    Attributes:
        code (str): The plan's code (e.g. `pbn_25`). Example: pbn_25.
        name (str): The plan's name in the caller's stored interface language (DAY-0860: descriptive words translated,
            brand tokens such as Zinn®, Moodle, WordPress and Pro kept verbatim; English until the plan's translation
            exists). Example: PBN 25.
        product_line (str): The product line the plan belongs to (e.g. `footprint_free`). Example: footprint_free.
        version (int): The pinned plan-version number.
    """

    code: str
    name: str
    product_line: str
    version: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        product_line = self.product_line

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "product_line": product_line,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        product_line = d.pop("product_line")

        version = d.pop("version")

        subscription_plan_ref = cls(
            code=code,
            name=name,
            product_line=product_line,
            version=version,
        )

        subscription_plan_ref.additional_properties = d
        return subscription_plan_ref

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
