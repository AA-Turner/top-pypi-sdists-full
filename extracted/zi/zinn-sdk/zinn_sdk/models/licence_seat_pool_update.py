from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.licence_seat_pool_update_source import LicenceSeatPoolUpdateSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="LicenceSeatPoolUpdate")


@_attrs_define
class LicenceSeatPoolUpdate:
    """Every field optional so a note can be corrected without restating the count; at least one is required. ⛔
    `seats_owned` on a pool-managed product is a `409`, not a silent no-op — see the endpoint.

        Attributes:
            seats_owned (int | Unset):
            source (LicenceSeatPoolUpdateSource | Unset):
            notes (str | Unset):
    """

    seats_owned: int | Unset = UNSET
    source: LicenceSeatPoolUpdateSource | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        seats_owned = self.seats_owned

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if seats_owned is not UNSET:
            field_dict["seats_owned"] = seats_owned
        if source is not UNSET:
            field_dict["source"] = source
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        seats_owned = d.pop("seats_owned", UNSET)

        _source = d.pop("source", UNSET)
        source: LicenceSeatPoolUpdateSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = LicenceSeatPoolUpdateSource(_source)

        notes = d.pop("notes", UNSET)

        licence_seat_pool_update = cls(
            seats_owned=seats_owned,
            source=source,
            notes=notes,
        )

        licence_seat_pool_update.additional_properties = d
        return licence_seat_pool_update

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
