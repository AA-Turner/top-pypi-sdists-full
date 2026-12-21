from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerVulnerabilitiesSecretsItem")


@_attrs_define
class ContainerVulnerabilitiesSecretsItem:
    """
    Attributes:
        rule (str): The scanner rule id, e.g. stripe-secret-token.
        category (str): The vendor or kind, e.g. Stripe.
        severity (str):
        title (str):
        target (str): The file in the image the secret is in.
    """

    rule: str
    category: str
    severity: str
    title: str
    target: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rule = self.rule

        category = self.category

        severity = self.severity

        title = self.title

        target = self.target

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rule": rule,
                "category": category,
                "severity": severity,
                "title": title,
                "target": target,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rule = d.pop("rule")

        category = d.pop("category")

        severity = d.pop("severity")

        title = d.pop("title")

        target = d.pop("target")

        container_vulnerabilities_secrets_item = cls(
            rule=rule,
            category=category,
            severity=severity,
            title=title,
            target=target,
        )

        container_vulnerabilities_secrets_item.additional_properties = d
        return container_vulnerabilities_secrets_item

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
