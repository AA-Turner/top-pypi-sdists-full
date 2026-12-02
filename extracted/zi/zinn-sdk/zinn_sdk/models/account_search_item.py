from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.account_search_item_kind import AccountSearchItemKind

T = TypeVar("T", bound="AccountSearchItem")


@_attrs_define
class AccountSearchItem:
    """
    Attributes:
        kind (AccountSearchItemKind):
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        label (str): What the row shows (a site's domain, a domain, a ticket subject in the customer's language, an
            invoice number).
        detail (str): A second line (a site's name, an invoice's issue date as YYYY-MM-DD); empty when there is none.
    """

    kind: AccountSearchItemKind
    id: UUID
    label: str
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        id = str(self.id)

        label = self.label

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "id": id,
                "label": label,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AccountSearchItemKind(d.pop("kind"))

        id = UUID(d.pop("id"))

        label = d.pop("label")

        detail = d.pop("detail")

        account_search_item = cls(
            kind=kind,
            id=id,
            label=label,
            detail=detail,
        )

        account_search_item.additional_properties = d
        return account_search_item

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
