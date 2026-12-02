from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.dns_holder_rows_removed_removed_item import DnsHolderRowsRemovedRemovedItem


T = TypeVar("T", bound="DnsHolderRowsRemoved")


@_attrs_define
class DnsHolderRowsRemoved:
    """
    Attributes:
        domain_id (UUID):
        removed (list[DnsHolderRowsRemovedRemovedItem]): The holder rows deleted at the provider. Empty when nothing was
            mixed.
    """

    domain_id: UUID
    removed: list[DnsHolderRowsRemovedRemovedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        removed = []
        for removed_item_data in self.removed:
            removed_item = removed_item_data.to_dict()
            removed.append(removed_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "removed": removed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_holder_rows_removed_removed_item import DnsHolderRowsRemovedRemovedItem  # noqa: PLC0415

        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        removed = []
        _removed = d.pop("removed")
        for removed_item_data in _removed:
            removed_item = DnsHolderRowsRemovedRemovedItem.from_dict(removed_item_data)

            removed.append(removed_item)

        dns_holder_rows_removed = cls(
            domain_id=domain_id,
            removed=removed,
        )

        dns_holder_rows_removed.additional_properties = d
        return dns_holder_rows_removed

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
