from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="HostingReason")


@_attrs_define
class HostingReason:
    """
    Attributes:
        code (str): A machine value — `covers_sites`, `installs_cms`, `includes_free_domain`, `within_budget`,
            `free_trial`, `purpose_pbn`, `cms_not_offered`, `visits_overage_above`, `over_budget`, … **Never a sentence**:
            every surface renders its own copy in its own language, and an English string minted in the engine would reach
            an Arabic page inside an RTL document. A code a client does not recognise is skipped, not rendered.
        value (Any): The number or key the reason is about (the site allowance, the CMS key, the price), or `null` where
            the code says everything.
    """

    code: str
    value: Any
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        value = d.pop("value")

        hosting_reason = cls(
            code=code,
            value=value,
        )

        hosting_reason.additional_properties = d
        return hosting_reason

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
