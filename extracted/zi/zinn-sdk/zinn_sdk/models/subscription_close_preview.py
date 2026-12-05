from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.subscription_status import SubscriptionStatus

if TYPE_CHECKING:
    from ..models.subscription_close_preview_money_back import SubscriptionClosePreviewMoneyBack


T = TypeVar("T", bound="SubscriptionClosePreview")


@_attrs_define
class SubscriptionClosePreview:
    """
    Attributes:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SubscriptionStatus): A subscription's lifecycle state.
        closable (bool): False when the plan has already ended.
        paid_until (datetime.datetime): The end of the period already paid for, given up by closing now.
        sites (int): Sites on this plan that go offline at once.
        money_back (SubscriptionClosePreviewMoneyBack):
    """

    subscription_id: UUID
    status: SubscriptionStatus
    closable: bool
    paid_until: datetime.datetime
    sites: int
    money_back: SubscriptionClosePreviewMoneyBack
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription_id = str(self.subscription_id)

        status = self.status.value

        closable = self.closable

        paid_until = self.paid_until.isoformat()

        sites = self.sites

        money_back = self.money_back.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "status": status,
                "closable": closable,
                "paid_until": paid_until,
                "sites": sites,
                "money_back": money_back,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.subscription_close_preview_money_back import SubscriptionClosePreviewMoneyBack  # noqa: PLC0415

        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        status = SubscriptionStatus(d.pop("status"))

        closable = d.pop("closable")

        paid_until = datetime.datetime.fromisoformat(d.pop("paid_until"))

        sites = d.pop("sites")

        money_back = SubscriptionClosePreviewMoneyBack.from_dict(d.pop("money_back"))

        subscription_close_preview = cls(
            subscription_id=subscription_id,
            status=status,
            closable=closable,
            paid_until=paid_until,
            sites=sites,
            money_back=money_back,
        )

        subscription_close_preview.additional_properties = d
        return subscription_close_preview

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
