from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminLifecycleStepTotals")


@_attrs_define
class AdminLifecycleStepTotals:
    """Per-step counts. Every key is always present; a zero means nobody did it.

    Attributes:
        sent (int):
        delivered (int):
        opened (int): First opens the mail provider reported — a floor
        clicked (int): Presses of the e-mail's own signed button — exact.
        trial_started (int):
        purchased (int):
        adopted (int): Did the thing the e-mail was for — created a first site after a no-site e-mail, or bought the
            promoted add-on after a cross-sell — within 14 days.
        unsubscribed (int):
        bounced (int):
    """

    sent: int
    delivered: int
    opened: int
    clicked: int
    trial_started: int
    purchased: int
    adopted: int
    unsubscribed: int
    bounced: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sent = self.sent

        delivered = self.delivered

        opened = self.opened

        clicked = self.clicked

        trial_started = self.trial_started

        purchased = self.purchased

        adopted = self.adopted

        unsubscribed = self.unsubscribed

        bounced = self.bounced

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sent": sent,
                "delivered": delivered,
                "opened": opened,
                "clicked": clicked,
                "trial_started": trial_started,
                "purchased": purchased,
                "adopted": adopted,
                "unsubscribed": unsubscribed,
                "bounced": bounced,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sent = d.pop("sent")

        delivered = d.pop("delivered")

        opened = d.pop("opened")

        clicked = d.pop("clicked")

        trial_started = d.pop("trial_started")

        purchased = d.pop("purchased")

        adopted = d.pop("adopted")

        unsubscribed = d.pop("unsubscribed")

        bounced = d.pop("bounced")

        admin_lifecycle_step_totals = cls(
            sent=sent,
            delivered=delivered,
            opened=opened,
            clicked=clicked,
            trial_started=trial_started,
            purchased=purchased,
            adopted=adopted,
            unsubscribed=unsubscribed,
            bounced=bounced,
        )

        admin_lifecycle_step_totals.additional_properties = d
        return admin_lifecycle_step_totals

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
