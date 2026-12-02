from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_notice_kind import SeoNoticeKind
from ..models.seo_notice_severity import SeoNoticeSeverity

if TYPE_CHECKING:
    from ..models.seo_notice_data import SeoNoticeData
    from ..models.seo_notice_site_email import SeoNoticeSiteEmail


T = TypeVar("T", bound="SeoNotice")


@_attrs_define
class SeoNotice:
    """
    Attributes:
        id (UUID):
        kind (SeoNoticeKind):
        event_type (str):
        severity (SeoNoticeSeverity):
        domain (str): The site it is about; empty for an organization-wide notice.
        created_at (datetime.datetime):
        acked (bool):
        data (SeoNoticeData): The event's display-safe facts (amounts in USD micros, dates, the site's own phrases and
            addresses).
        title (str):
        message (str):
        site_email (SeoNoticeSiteEmail):
    """

    id: UUID
    kind: SeoNoticeKind
    event_type: str
    severity: SeoNoticeSeverity
    domain: str
    created_at: datetime.datetime
    acked: bool
    data: SeoNoticeData
    title: str
    message: str
    site_email: SeoNoticeSiteEmail
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        event_type = self.event_type

        severity = self.severity.value

        domain = self.domain

        created_at = self.created_at.isoformat()

        acked = self.acked

        data = self.data.to_dict()

        title = self.title

        message = self.message

        site_email = self.site_email.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "event_type": event_type,
                "severity": severity,
                "domain": domain,
                "created_at": created_at,
                "acked": acked,
                "data": data,
                "title": title,
                "message": message,
                "site_email": site_email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_notice_data import SeoNoticeData  # noqa: PLC0415
        from ..models.seo_notice_site_email import SeoNoticeSiteEmail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SeoNoticeKind(d.pop("kind"))

        event_type = d.pop("event_type")

        severity = SeoNoticeSeverity(d.pop("severity"))

        domain = d.pop("domain")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        acked = d.pop("acked")

        data = SeoNoticeData.from_dict(d.pop("data"))

        title = d.pop("title")

        message = d.pop("message")

        site_email = SeoNoticeSiteEmail.from_dict(d.pop("site_email"))

        seo_notice = cls(
            id=id,
            kind=kind,
            event_type=event_type,
            severity=severity,
            domain=domain,
            created_at=created_at,
            acked=acked,
            data=data,
            title=title,
            message=message,
            site_email=site_email,
        )

        seo_notice.additional_properties = d
        return seo_notice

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
