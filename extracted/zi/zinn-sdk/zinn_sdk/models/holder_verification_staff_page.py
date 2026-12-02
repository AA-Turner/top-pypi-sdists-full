from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.holder_verification_staff import HolderVerificationStaff


T = TypeVar("T", bound="HolderVerificationStaffPage")


@_attrs_define
class HolderVerificationStaffPage:
    """
    Attributes:
        items (list[HolderVerificationStaff]):
        total (int):
        document_key_configured (bool):
    """

    items: list[HolderVerificationStaff]
    total: int
    document_key_configured: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        total = self.total

        document_key_configured = self.document_key_configured

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "total": total,
                "document_key_configured": document_key_configured,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.holder_verification_staff import HolderVerificationStaff  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = HolderVerificationStaff.from_dict(items_item_data)

            items.append(items_item)

        total = d.pop("total")

        document_key_configured = d.pop("document_key_configured")

        holder_verification_staff_page = cls(
            items=items,
            total=total,
            document_key_configured=document_key_configured,
        )

        holder_verification_staff_page.additional_properties = d
        return holder_verification_staff_page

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
