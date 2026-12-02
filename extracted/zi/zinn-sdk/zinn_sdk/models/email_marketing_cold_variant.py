from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdVariant")


@_attrs_define
class EmailMarketingColdVariant:
    """
    Attributes:
        body (str):
        label (str | Unset): A to E (set by the server from the order).
        subject (str | Unset):
        weight (int | Unset):
    """

    body: str
    label: str | Unset = UNSET
    subject: str | Unset = UNSET
    weight: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        body = self.body

        label = self.label

        subject = self.subject

        weight = self.weight

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "body": body,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if subject is not UNSET:
            field_dict["subject"] = subject
        if weight is not UNSET:
            field_dict["weight"] = weight

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        body = d.pop("body")

        label = d.pop("label", UNSET)

        subject = d.pop("subject", UNSET)

        weight = d.pop("weight", UNSET)

        email_marketing_cold_variant = cls(
            body=body,
            label=label,
            subject=subject,
            weight=weight,
        )

        email_marketing_cold_variant.additional_properties = d
        return email_marketing_cold_variant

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
