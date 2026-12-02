from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_subscription_status import PartnerSubscriptionStatus

T = TypeVar("T", bound="PartnerSubscription")


@_attrs_define
class PartnerSubscription:
    """
    Attributes:
        subscription_id (UUID):
        org_id (UUID):
        plan_code (str):
        status (PartnerSubscriptionStatus): Unchanged by a cancel — the subscription stays `active` until its period
            ends.
        auto_renew (bool): Whether it charges again at `current_period_end`. `false` after a cancel.
        current_period_end (datetime.datetime):
        ends_at (datetime.datetime | None): When service stops: `current_period_end` while renewal is off, `null` while
            it renews.
        refunded (bool): Always `false`. This route never moves money.
    """

    subscription_id: UUID
    org_id: UUID
    plan_code: str
    status: PartnerSubscriptionStatus
    auto_renew: bool
    current_period_end: datetime.datetime
    ends_at: datetime.datetime | None
    refunded: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription_id = str(self.subscription_id)

        org_id = str(self.org_id)

        plan_code = self.plan_code

        status = self.status.value

        auto_renew = self.auto_renew

        current_period_end = self.current_period_end.isoformat()

        ends_at: None | str
        if isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        refunded = self.refunded

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "org_id": org_id,
                "plan_code": plan_code,
                "status": status,
                "auto_renew": auto_renew,
                "current_period_end": current_period_end,
                "ends_at": ends_at,
                "refunded": refunded,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        org_id = UUID(d.pop("org_id"))

        plan_code = d.pop("plan_code")

        status = PartnerSubscriptionStatus(d.pop("status"))

        auto_renew = d.pop("auto_renew")

        current_period_end = datetime.datetime.fromisoformat(d.pop("current_period_end"))

        def _parse_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        refunded = d.pop("refunded")

        partner_subscription = cls(
            subscription_id=subscription_id,
            org_id=org_id,
            plan_code=plan_code,
            status=status,
            auto_renew=auto_renew,
            current_period_end=current_period_end,
            ends_at=ends_at,
            refunded=refunded,
        )

        partner_subscription.additional_properties = d
        return partner_subscription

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
