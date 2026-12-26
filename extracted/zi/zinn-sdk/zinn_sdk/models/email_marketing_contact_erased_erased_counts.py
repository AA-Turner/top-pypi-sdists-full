from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingContactErasedErasedCounts")


@_attrs_define
class EmailMarketingContactErasedErasedCounts:
    """
    Attributes:
        lists (int):
        tags (int):
        flows (int):
        email_deliveries (int):
        sms_deliveries (int):
        consents_kept (int):
    """

    lists: int
    tags: int
    flows: int
    email_deliveries: int
    sms_deliveries: int
    consents_kept: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lists = self.lists

        tags = self.tags

        flows = self.flows

        email_deliveries = self.email_deliveries

        sms_deliveries = self.sms_deliveries

        consents_kept = self.consents_kept

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lists": lists,
                "tags": tags,
                "flows": flows,
                "email_deliveries": email_deliveries,
                "sms_deliveries": sms_deliveries,
                "consents_kept": consents_kept,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        lists = d.pop("lists")

        tags = d.pop("tags")

        flows = d.pop("flows")

        email_deliveries = d.pop("email_deliveries")

        sms_deliveries = d.pop("sms_deliveries")

        consents_kept = d.pop("consents_kept")

        email_marketing_contact_erased_erased_counts = cls(
            lists=lists,
            tags=tags,
            flows=flows,
            email_deliveries=email_deliveries,
            sms_deliveries=sms_deliveries,
            consents_kept=consents_kept,
        )

        email_marketing_contact_erased_erased_counts.additional_properties = d
        return email_marketing_contact_erased_erased_counts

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
