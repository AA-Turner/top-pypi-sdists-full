from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.impersonation_subject import ImpersonationSubject


T = TypeVar("T", bound="ImpersonationGrant")


@_attrs_define
class ImpersonationGrant:
    """An audit-logged hand-off into a customer account. `url` carries a **single-use ticket in its fragment**; the
    customer dashboard redeems it for a session token. No token is returned here — the admin console must never hold a
    customer credential.

        Attributes:
            url (str): The dashboard hand-off URL, `https://app.zinndigital.com/impersonate#ticket=…`. The ticket is single-
                use and valid for five minutes.
            expires_at (datetime.datetime): When the granted session itself expires (not the ticket).
            session_id (str): The ImpersonationSession id (for exit / audit correlation).
            subject (ImpersonationSubject): Who is being impersonated — the target org and its account-holder user (the most
                senior membership present, which is not always a row with role `owner`).
    """

    url: str
    expires_at: datetime.datetime
    session_id: str
    subject: ImpersonationSubject
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        expires_at = self.expires_at.isoformat()

        session_id = self.session_id

        subject = self.subject.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "expires_at": expires_at,
                "session_id": session_id,
                "subject": subject,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.impersonation_subject import ImpersonationSubject  # noqa: PLC0415

        d = dict(src_dict)
        url = d.pop("url")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        session_id = d.pop("session_id")

        subject = ImpersonationSubject.from_dict(d.pop("subject"))

        impersonation_grant = cls(
            url=url,
            expires_at=expires_at,
            session_id=session_id,
            subject=subject,
        )

        impersonation_grant.additional_properties = d
        return impersonation_grant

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
