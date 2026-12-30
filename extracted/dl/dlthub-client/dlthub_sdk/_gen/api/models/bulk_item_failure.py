from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

T = TypeVar("T", bound="BulkItemFailure")


@_attrs_define
class BulkItemFailure:
    """
    Attributes:
        detail (str): Why it failed.
        ref (str): The item that failed, by its id or natural key.
    """

    detail: str
    ref: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        detail = self.detail

        ref = self.ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "detail": detail,
                "ref": ref,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        detail = d.pop("detail")

        ref = d.pop("ref")

        bulk_item_failure = cls(
            detail=detail,
            ref=ref,
        )

        bulk_item_failure.additional_properties = d
        return bulk_item_failure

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
