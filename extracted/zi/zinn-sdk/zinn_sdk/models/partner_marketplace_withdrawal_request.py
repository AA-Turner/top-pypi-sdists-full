from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerMarketplaceWithdrawalRequest")


@_attrs_define
class PartnerMarketplaceWithdrawalRequest:
    """
    Attributes:
        slugs (list[str]): V1 listing slugs.
        id (str | Unset): The sender's own event id, for its logs and ours.
        reason (str | Unset): Why, in V1's words (`seller_banned`, `removed`, `retired`, ...).
    """

    slugs: list[str]
    id: str | Unset = UNSET
    reason: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        slugs = self.slugs

        id = self.id

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "slugs": slugs,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slugs = cast(list[str], d.pop("slugs"))

        id = d.pop("id", UNSET)

        reason = d.pop("reason", UNSET)

        partner_marketplace_withdrawal_request = cls(
            slugs=slugs,
            id=id,
            reason=reason,
        )

        return partner_marketplace_withdrawal_request
