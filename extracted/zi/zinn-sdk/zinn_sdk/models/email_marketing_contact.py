from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_contact_status import EmailMarketingContactStatus

if TYPE_CHECKING:
    from ..models.email_marketing_contact_attributes import EmailMarketingContactAttributes


T = TypeVar("T", bound="EmailMarketingContact")


@_attrs_define
class EmailMarketingContact:
    """
    Attributes:
        id (UUID):
        email (str):
        phone (str): E.164 mobile number, or empty.
        locale (str):
        status (EmailMarketingContactStatus):
        attributes (EmailMarketingContactAttributes):
        created_at (datetime.datetime):
    """

    id: UUID
    email: str
    phone: str
    locale: str
    status: EmailMarketingContactStatus
    attributes: EmailMarketingContactAttributes
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        phone = self.phone

        locale = self.locale

        status = self.status.value

        attributes = self.attributes.to_dict()

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "phone": phone,
                "locale": locale,
                "status": status,
                "attributes": attributes,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_contact_attributes import EmailMarketingContactAttributes  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        phone = d.pop("phone")

        locale = d.pop("locale")

        status = EmailMarketingContactStatus(d.pop("status"))

        attributes = EmailMarketingContactAttributes.from_dict(d.pop("attributes"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        email_marketing_contact = cls(
            id=id,
            email=email,
            phone=phone,
            locale=locale,
            status=status,
            attributes=attributes,
            created_at=created_at,
        )

        email_marketing_contact.additional_properties = d
        return email_marketing_contact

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
