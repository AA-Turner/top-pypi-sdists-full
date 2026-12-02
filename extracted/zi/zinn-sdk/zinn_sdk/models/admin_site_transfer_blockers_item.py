from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_site_transfer_blockers_item_side import AdminSiteTransferBlockersItemSide
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminSiteTransferBlockersItem")


@_attrs_define
class AdminSiteTransferBlockersItem:
    """
    Attributes:
        code (str | Unset):
        side (AdminSiteTransferBlockersItemSide | Unset):
    """

    code: str | Unset = UNSET
    side: AdminSiteTransferBlockersItemSide | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        side: str | Unset = UNSET
        if not isinstance(self.side, Unset):
            side = self.side.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if code is not UNSET:
            field_dict["code"] = code
        if side is not UNSET:
            field_dict["side"] = side

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code", UNSET)

        _side = d.pop("side", UNSET)
        side: AdminSiteTransferBlockersItemSide | Unset
        if isinstance(_side, Unset):
            side = UNSET
        else:
            side = AdminSiteTransferBlockersItemSide(_side)

        admin_site_transfer_blockers_item = cls(
            code=code,
            side=side,
        )

        admin_site_transfer_blockers_item.additional_properties = d
        return admin_site_transfer_blockers_item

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
