from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.bulk_cdn_rebalance_moves_item_reason import BulkCdnRebalanceMovesItemReason

T = TypeVar("T", bound="BulkCdnRebalanceMovesItem")


@_attrs_define
class BulkCdnRebalanceMovesItem:
    """
    Attributes:
        site_id (UUID):
        primary_domain (str):
        from_vendor (str):
        to_vendor (str):
        reason (BulkCdnRebalanceMovesItemReason):
    """

    site_id: UUID
    primary_domain: str
    from_vendor: str
    to_vendor: str
    reason: BulkCdnRebalanceMovesItemReason

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        from_vendor = self.from_vendor

        to_vendor = self.to_vendor

        reason = self.reason.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
                "from_vendor": from_vendor,
                "to_vendor": to_vendor,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        from_vendor = d.pop("from_vendor")

        to_vendor = d.pop("to_vendor")

        reason = BulkCdnRebalanceMovesItemReason(d.pop("reason"))

        bulk_cdn_rebalance_moves_item = cls(
            site_id=site_id,
            primary_domain=primary_domain,
            from_vendor=from_vendor,
            to_vendor=to_vendor,
            reason=reason,
        )

        return bulk_cdn_rebalance_moves_item
