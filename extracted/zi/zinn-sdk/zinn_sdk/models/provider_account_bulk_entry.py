from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.provider_account_bulk_entry_credentials import ProviderAccountBulkEntryCredentials


T = TypeVar("T", bound="ProviderAccountBulkEntry")


@_attrs_define
class ProviderAccountBulkEntry:
    """One account inside a bulk add — only what differs from the batch header.

    Attributes:
        label (str):
        credentials (ProviderAccountBulkEntryCredentials): This account's credential bundle. Written straight to Vault
            at its own path — one secret per account, never one shared bundle for the batch.
        capacity (int | None | Unset): Overrides the batch `capacity` for this entry alone. Send `null` to give this one
            account no ceiling while the rest of the batch has one.
        notes (str | Unset):
    """

    label: str
    credentials: ProviderAccountBulkEntryCredentials
    capacity: int | None | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        credentials = self.credentials.to_dict()

        capacity: int | None | Unset
        if isinstance(self.capacity, Unset):
            capacity = UNSET
        else:
            capacity = self.capacity

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "credentials": credentials,
            }
        )
        if capacity is not UNSET:
            field_dict["capacity"] = capacity
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.provider_account_bulk_entry_credentials import ProviderAccountBulkEntryCredentials  # noqa: PLC0415

        d = dict(src_dict)
        label = d.pop("label")

        credentials = ProviderAccountBulkEntryCredentials.from_dict(d.pop("credentials"))

        def _parse_capacity(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        capacity = _parse_capacity(d.pop("capacity", UNSET))

        notes = d.pop("notes", UNSET)

        provider_account_bulk_entry = cls(
            label=label,
            credentials=credentials,
            capacity=capacity,
            notes=notes,
        )

        provider_account_bulk_entry.additional_properties = d
        return provider_account_bulk_entry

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
