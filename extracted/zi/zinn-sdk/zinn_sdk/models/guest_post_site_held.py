from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.guest_post_site_held_hold_reason import GuestPostSiteHeldHoldReason
from ..models.guest_post_site_held_review import GuestPostSiteHeldReview

T = TypeVar("T", bound="GuestPostSiteHeld")


@_attrs_define
class GuestPostSiteHeld:
    """P5-130. One guest-post site as the staff plausibility review sees it.

    Attributes:
        site_uid (str):
        domain (str): The real domain (empty while the feed is blurred).
        dr (int | None):
        price_from_minor (int | None): Integer minor units.
        currency (str):
        hold_reason (GuestPostSiteHeldHoldReason): The rule's verdict, recomputed by every sync; empty when the rule
            passes it.
        review (GuestPostSiteHeldReview): The staff decision; empty means the rule decides.
        reviewed_at (datetime.datetime | None):
        shown (bool): Whether buyers can see the row now.
    """

    site_uid: str
    domain: str
    dr: int | None
    price_from_minor: int | None
    currency: str
    hold_reason: GuestPostSiteHeldHoldReason
    review: GuestPostSiteHeldReview
    reviewed_at: datetime.datetime | None
    shown: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_uid = self.site_uid

        domain = self.domain

        dr: int | None
        dr = self.dr

        price_from_minor: int | None
        price_from_minor = self.price_from_minor

        currency = self.currency

        hold_reason = self.hold_reason.value

        review = self.review.value

        reviewed_at: None | str
        if isinstance(self.reviewed_at, datetime.datetime):
            reviewed_at = self.reviewed_at.isoformat()
        else:
            reviewed_at = self.reviewed_at

        shown = self.shown

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_uid": site_uid,
                "domain": domain,
                "dr": dr,
                "price_from_minor": price_from_minor,
                "currency": currency,
                "hold_reason": hold_reason,
                "review": review,
                "reviewed_at": reviewed_at,
                "shown": shown,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_uid = d.pop("site_uid")

        domain = d.pop("domain")

        def _parse_dr(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        dr = _parse_dr(d.pop("dr"))

        def _parse_price_from_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_from_minor = _parse_price_from_minor(d.pop("price_from_minor"))

        currency = d.pop("currency")

        hold_reason = GuestPostSiteHeldHoldReason(d.pop("hold_reason"))

        review = GuestPostSiteHeldReview(d.pop("review"))

        def _parse_reviewed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reviewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return reviewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        reviewed_at = _parse_reviewed_at(d.pop("reviewed_at"))

        shown = d.pop("shown")

        guest_post_site_held = cls(
            site_uid=site_uid,
            domain=domain,
            dr=dr,
            price_from_minor=price_from_minor,
            currency=currency,
            hold_reason=hold_reason,
            review=review,
            reviewed_at=reviewed_at,
            shown=shown,
        )

        guest_post_site_held.additional_properties = d
        return guest_post_site_held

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
