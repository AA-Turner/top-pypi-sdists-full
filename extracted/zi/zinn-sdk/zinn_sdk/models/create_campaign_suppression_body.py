from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.create_campaign_suppression_body_reason import CreateCampaignSuppressionBodyReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateCampaignSuppressionBody")


@_attrs_define
class CreateCampaignSuppressionBody:
    """
    Attributes:
        email (str):
        reason (CreateCampaignSuppressionBodyReason):
        note (str | Unset):
    """

    email: str
    reason: CreateCampaignSuppressionBodyReason
    note: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        reason = self.reason.value

        note = self.note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "reason": reason,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        reason = CreateCampaignSuppressionBodyReason(d.pop("reason"))

        note = d.pop("note", UNSET)

        create_campaign_suppression_body = cls(
            email=email,
            reason=reason,
            note=note,
        )

        return create_campaign_suppression_body
