from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="DeleteCampaignResponse200")


@_attrs_define
class DeleteCampaignResponse200:
    """
    Attributes:
        deleted (bool):
        delivery_rows_purged (int):
    """

    deleted: bool
    delivery_rows_purged: int

    def to_dict(self) -> dict[str, Any]:
        deleted = self.deleted

        delivery_rows_purged = self.delivery_rows_purged

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "deleted": deleted,
                "delivery_rows_purged": delivery_rows_purged,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        deleted = d.pop("deleted")

        delivery_rows_purged = d.pop("delivery_rows_purged")

        delete_campaign_response_200 = cls(
            deleted=deleted,
            delivery_rows_purged=delivery_rows_purged,
        )

        return delete_campaign_response_200
