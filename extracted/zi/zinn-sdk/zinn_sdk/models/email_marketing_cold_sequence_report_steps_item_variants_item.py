from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdSequenceReportStepsItemVariantsItem")


@_attrs_define
class EmailMarketingColdSequenceReportStepsItemVariantsItem:
    """
    Attributes:
        label (str):
        sent (int):
        replies (int):
        reply_rate (float): Percent of sent.
        bounces (int):
        unsubscribes (int):
        subject (str | Unset):
    """

    label: str
    sent: int
    replies: int
    reply_rate: float
    bounces: int
    unsubscribes: int
    subject: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        sent = self.sent

        replies = self.replies

        reply_rate = self.reply_rate

        bounces = self.bounces

        unsubscribes = self.unsubscribes

        subject = self.subject

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "sent": sent,
                "replies": replies,
                "reply_rate": reply_rate,
                "bounces": bounces,
                "unsubscribes": unsubscribes,
            }
        )
        if subject is not UNSET:
            field_dict["subject"] = subject

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        sent = d.pop("sent")

        replies = d.pop("replies")

        reply_rate = d.pop("reply_rate")

        bounces = d.pop("bounces")

        unsubscribes = d.pop("unsubscribes")

        subject = d.pop("subject", UNSET)

        email_marketing_cold_sequence_report_steps_item_variants_item = cls(
            label=label,
            sent=sent,
            replies=replies,
            reply_rate=reply_rate,
            bounces=bounces,
            unsubscribes=unsubscribes,
            subject=subject,
        )

        email_marketing_cold_sequence_report_steps_item_variants_item.additional_properties = d
        return email_marketing_cold_sequence_report_steps_item_variants_item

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
