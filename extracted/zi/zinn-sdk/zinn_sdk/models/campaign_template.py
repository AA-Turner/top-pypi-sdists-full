from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.campaign_template_purpose import CampaignTemplatePurpose

T = TypeVar("T", bound="CampaignTemplate")


@_attrs_define
class CampaignTemplate:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        purpose (CampaignTemplatePurpose):
        subject (str):
        body (str):
        channels (list[str]):
        archived (bool):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    name: str
    purpose: CampaignTemplatePurpose
    subject: str
    body: str
    channels: list[str]
    archived: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        purpose = self.purpose.value

        subject = self.subject

        body = self.body

        channels = self.channels

        archived = self.archived

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "purpose": purpose,
                "subject": subject,
                "body": body,
                "channels": channels,
                "archived": archived,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        purpose = CampaignTemplatePurpose(d.pop("purpose"))

        subject = d.pop("subject")

        body = d.pop("body")

        channels = cast(list[str], d.pop("channels"))

        archived = d.pop("archived")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        campaign_template = cls(
            id=id,
            org_id=org_id,
            name=name,
            purpose=purpose,
            subject=subject,
            body=body,
            channels=channels,
            archived=archived,
            created_at=created_at,
            updated_at=updated_at,
        )

        return campaign_template
