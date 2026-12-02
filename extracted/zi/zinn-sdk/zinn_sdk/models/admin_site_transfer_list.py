from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_site_transfer import AdminSiteTransfer


T = TypeVar("T", bound="AdminSiteTransferList")


@_attrs_define
class AdminSiteTransferList:
    """
    Attributes:
        transfers (list[AdminSiteTransfer]):
    """

    transfers: list[AdminSiteTransfer]

    def to_dict(self) -> dict[str, Any]:
        transfers = []
        for transfers_item_data in self.transfers:
            transfers_item = transfers_item_data.to_dict()
            transfers.append(transfers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "transfers": transfers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_site_transfer import AdminSiteTransfer  # noqa: PLC0415

        d = dict(src_dict)
        transfers = []
        _transfers = d.pop("transfers")
        for transfers_item_data in _transfers:
            transfers_item = AdminSiteTransfer.from_dict(transfers_item_data)

            transfers.append(transfers_item)

        admin_site_transfer_list = cls(
            transfers=transfers,
        )

        return admin_site_transfer_list
