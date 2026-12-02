from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAdminScannerBlockSwitchBody")


@_attrs_define
class SetAdminScannerBlockSwitchBody:
    """
    Attributes:
        enforce (bool):
        canary_boxes (list[str] | Unset):  Example: ['zinn-worker-ash-1'].
    """

    enforce: bool
    canary_boxes: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enforce = self.enforce

        canary_boxes: list[str] | Unset = UNSET
        if not isinstance(self.canary_boxes, Unset):
            canary_boxes = self.canary_boxes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enforce": enforce,
            }
        )
        if canary_boxes is not UNSET:
            field_dict["canary_boxes"] = canary_boxes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enforce = d.pop("enforce")

        canary_boxes = cast(list[str], d.pop("canary_boxes", UNSET))

        set_admin_scanner_block_switch_body = cls(
            enforce=enforce,
            canary_boxes=canary_boxes,
        )

        set_admin_scanner_block_switch_body.additional_properties = d
        return set_admin_scanner_block_switch_body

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
