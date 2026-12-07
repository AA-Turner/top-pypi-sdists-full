from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_app_mail_status import EmailMarketingAppMailStatus

T = TypeVar("T", bound="EmailMarketingAppMail")


@_attrs_define
class EmailMarketingAppMail:
    """
    Attributes:
        id (UUID):
        to (str):
        subject (str):
        status (EmailMarketingAppMailStatus):
        detail (str): A code when it failed (never the server's raw reply).
        provider_message_id (str):
        created_at (datetime.datetime):
    """

    id: UUID
    to: str
    subject: str
    status: EmailMarketingAppMailStatus
    detail: str
    provider_message_id: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        to = self.to

        subject = self.subject

        status = self.status.value

        detail = self.detail

        provider_message_id = self.provider_message_id

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "to": to,
                "subject": subject,
                "status": status,
                "detail": detail,
                "provider_message_id": provider_message_id,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        to = d.pop("to")

        subject = d.pop("subject")

        status = EmailMarketingAppMailStatus(d.pop("status"))

        detail = d.pop("detail")

        provider_message_id = d.pop("provider_message_id")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        email_marketing_app_mail = cls(
            id=id,
            to=to,
            subject=subject,
            status=status,
            detail=detail,
            provider_message_id=provider_message_id,
            created_at=created_at,
        )

        email_marketing_app_mail.additional_properties = d
        return email_marketing_app_mail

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
