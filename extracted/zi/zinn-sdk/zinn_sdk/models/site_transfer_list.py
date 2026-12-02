from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_transfer import SiteTransfer


T = TypeVar("T", bound="SiteTransferList")


@_attrs_define
class SiteTransferList:
    """
    Attributes:
        transfers (list[SiteTransfer]):
        org_ids (list[UUID]): The caller's own organization ids — what they give to somebody transferring them a site.
            See `SiteTransferProposal.target_org_id` for why transfers are addressed this way.
    """

    transfers: list[SiteTransfer]
    org_ids: list[UUID]

    def to_dict(self) -> dict[str, Any]:
        transfers = []
        for transfers_item_data in self.transfers:
            transfers_item = transfers_item_data.to_dict()
            transfers.append(transfers_item)

        org_ids = []
        for org_ids_item_data in self.org_ids:
            org_ids_item = str(org_ids_item_data)
            org_ids.append(org_ids_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "transfers": transfers,
                "org_ids": org_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_transfer import SiteTransfer  # noqa: PLC0415

        d = dict(src_dict)
        transfers = []
        _transfers = d.pop("transfers")
        for transfers_item_data in _transfers:
            transfers_item = SiteTransfer.from_dict(transfers_item_data)

            transfers.append(transfers_item)

        org_ids = []
        _org_ids = d.pop("org_ids")
        for org_ids_item_data in _org_ids:
            org_ids_item = UUID(org_ids_item_data)

            org_ids.append(org_ids_item)

        site_transfer_list = cls(
            transfers=transfers,
            org_ids=org_ids,
        )

        return site_transfer_list
