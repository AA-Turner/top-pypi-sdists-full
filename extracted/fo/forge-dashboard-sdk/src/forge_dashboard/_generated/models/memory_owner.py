from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="MemoryOwner")



@_attrs_define
class MemoryOwner:
    """ One large in-memory store.

        Attributes:
            name (str): Which store, such as `snapshot`, `job_logs` or `images`.
            entries (int): How many items the store holds.
            bytes_ (int): What the store holds, in bytes.
            approximate (bool): True when `bytes` is an estimate, false when it is counted exactly.
     """

    name: str
    entries: int
    bytes_: int
    approximate: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        name = self.name

        entries = self.entries

        bytes_ = self.bytes_

        approximate = self.approximate


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
            "entries": entries,
            "bytes": bytes_,
            "approximate": approximate,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        entries = d.pop("entries")

        bytes_ = d.pop("bytes")

        approximate = d.pop("approximate")

        memory_owner = cls(
            name=name,
            entries=entries,
            bytes_=bytes_,
            approximate=approximate,
        )


        memory_owner.additional_properties = d
        return memory_owner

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
