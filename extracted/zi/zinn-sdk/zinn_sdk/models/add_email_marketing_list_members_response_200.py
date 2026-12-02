from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AddEmailMarketingListMembersResponse200")


@_attrs_define
class AddEmailMarketingListMembersResponse200:
    """
    Attributes:
        added (int):
        not_contacts (list[str]):
    """

    added: int
    not_contacts: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        added = self.added

        not_contacts = self.not_contacts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "added": added,
                "not_contacts": not_contacts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        added = d.pop("added")

        not_contacts = cast(list[str], d.pop("not_contacts"))

        add_email_marketing_list_members_response_200 = cls(
            added=added,
            not_contacts=not_contacts,
        )

        add_email_marketing_list_members_response_200.additional_properties = d
        return add_email_marketing_list_members_response_200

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
