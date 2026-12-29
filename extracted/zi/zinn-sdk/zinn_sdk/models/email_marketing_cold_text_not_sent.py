from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_text_not_sent_state import EmailMarketingColdTextNotSentState

T = TypeVar("T", bound="EmailMarketingColdTextNotSent")


@_attrs_define
class EmailMarketingColdTextNotSent:
    """
    Attributes:
        id (UUID):
        email (str):
        step (int): Zero-based position of the step.
        state (EmailMarketingColdTextNotSentState):
        reason (str): For example `no_credit`, `no_consent`, `stopped`.
        can_retry (bool):
        due_at (datetime.datetime):
    """

    id: UUID
    email: str
    step: int
    state: EmailMarketingColdTextNotSentState
    reason: str
    can_retry: bool
    due_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        step = self.step

        state = self.state.value

        reason = self.reason

        can_retry = self.can_retry

        due_at = self.due_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "step": step,
                "state": state,
                "reason": reason,
                "can_retry": can_retry,
                "due_at": due_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        step = d.pop("step")

        state = EmailMarketingColdTextNotSentState(d.pop("state"))

        reason = d.pop("reason")

        can_retry = d.pop("can_retry")

        due_at = datetime.datetime.fromisoformat(d.pop("due_at"))

        email_marketing_cold_text_not_sent = cls(
            id=id,
            email=email,
            step=step,
            state=state,
            reason=reason,
            can_retry=can_retry,
            due_at=due_at,
        )

        email_marketing_cold_text_not_sent.additional_properties = d
        return email_marketing_cold_text_not_sent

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
