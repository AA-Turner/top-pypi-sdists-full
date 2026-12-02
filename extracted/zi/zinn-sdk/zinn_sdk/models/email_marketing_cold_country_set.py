from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_country_set_rule import EmailMarketingColdCountrySetRule
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdCountrySet")


@_attrs_define
class EmailMarketingColdCountrySet:
    """
    Attributes:
        rule (EmailMarketingColdCountrySetRule):
        acknowledged (bool | Unset): Required (true) for any rule other than the default.
    """

    rule: EmailMarketingColdCountrySetRule
    acknowledged: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rule = self.rule.value

        acknowledged = self.acknowledged

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rule": rule,
            }
        )
        if acknowledged is not UNSET:
            field_dict["acknowledged"] = acknowledged

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rule = EmailMarketingColdCountrySetRule(d.pop("rule"))

        acknowledged = d.pop("acknowledged", UNSET)

        email_marketing_cold_country_set = cls(
            rule=rule,
            acknowledged=acknowledged,
        )

        email_marketing_cold_country_set.additional_properties = d
        return email_marketing_cold_country_set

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
