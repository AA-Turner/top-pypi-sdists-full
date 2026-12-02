from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceReviewVendor")


@_attrs_define
class MarketplaceReviewVendor:
    """
    Attributes:
        id (UUID):
        display_name (str):
        state (str):
        is_first_party (bool): Our own listings skip the queue entirely (docs/78 §6, ruling 7). Shown here so a reviewer
            who finds one in the queue knows something is wrong.
    """

    id: UUID
    display_name: str
    state: str
    is_first_party: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        display_name = self.display_name

        state = self.state

        is_first_party = self.is_first_party

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "display_name": display_name,
                "state": state,
                "is_first_party": is_first_party,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        display_name = d.pop("display_name")

        state = d.pop("state")

        is_first_party = d.pop("is_first_party")

        marketplace_review_vendor = cls(
            id=id,
            display_name=display_name,
            state=state,
            is_first_party=is_first_party,
        )

        marketplace_review_vendor.additional_properties = d
        return marketplace_review_vendor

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
