from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.cdn_move_offer_reason import CdnMoveOfferReason

T = TypeVar("T", bound="CdnMoveOffer")


@_attrs_define
class CdnMoveOffer:
    """An open "Move it now" offer (CDNMOVE-ASK): the site is suspended on your own CDN account and we will move it to your
    other one when you click.

        Attributes:
            id (str): The suspension episode the offer belongs to.
            account_id (str): The account we offer to move the site onto.
            account_label (str): Your own name for that account, as you typed it.
            vendor (str): The CDN that account is with.
            expires_at (datetime.datetime):
            available (bool): The offer can be accepted right now.
            reason (CdnMoveOfferReason): Why `available` is false; empty when it is true.
            changes_nameservers (bool): The move needs the domain's nameservers changed at its registrar.
            needs_footprint_ack (bool): A Footprint-Free site: moving onto one account of your own links it to every other
                site on that account.
    """

    id: str
    account_id: str
    account_label: str
    vendor: str
    expires_at: datetime.datetime
    available: bool
    reason: CdnMoveOfferReason
    changes_nameservers: bool
    needs_footprint_ack: bool

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        account_id = self.account_id

        account_label = self.account_label

        vendor = self.vendor

        expires_at = self.expires_at.isoformat()

        available = self.available

        reason = self.reason.value

        changes_nameservers = self.changes_nameservers

        needs_footprint_ack = self.needs_footprint_ack

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "account_id": account_id,
                "account_label": account_label,
                "vendor": vendor,
                "expires_at": expires_at,
                "available": available,
                "reason": reason,
                "changes_nameservers": changes_nameservers,
                "needs_footprint_ack": needs_footprint_ack,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        account_id = d.pop("account_id")

        account_label = d.pop("account_label")

        vendor = d.pop("vendor")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        available = d.pop("available")

        reason = CdnMoveOfferReason(d.pop("reason"))

        changes_nameservers = d.pop("changes_nameservers")

        needs_footprint_ack = d.pop("needs_footprint_ack")

        cdn_move_offer = cls(
            id=id,
            account_id=account_id,
            account_label=account_label,
            vendor=vendor,
            expires_at=expires_at,
            available=available,
            reason=reason,
            changes_nameservers=changes_nameservers,
            needs_footprint_ack=needs_footprint_ack,
        )

        return cdn_move_offer
