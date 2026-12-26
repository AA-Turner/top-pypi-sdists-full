from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_contact_status import EmailMarketingContactStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_contact_attributes import EmailMarketingContactAttributes
    from ..models.email_marketing_tag_ref import EmailMarketingTagRef


T = TypeVar("T", bound="EmailMarketingContactProfileContact")


@_attrs_define
class EmailMarketingContactProfileContact:
    """
    Attributes:
        id (UUID):
        email (str):
        phone (str): E.164 mobile number, or empty.
        locale (str):
        status (EmailMarketingContactStatus):
        attributes (EmailMarketingContactAttributes):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        erased (bool): True once the contact was erased.
        tags (list[EmailMarketingTagRef] | Unset): The tags on this contact, by name.
        zb_status (str | Unset): Export only: the last ZeroBounce verdict.
    """

    id: UUID
    email: str
    phone: str
    locale: str
    status: EmailMarketingContactStatus
    attributes: EmailMarketingContactAttributes
    created_at: datetime.datetime
    updated_at: datetime.datetime
    erased: bool
    tags: list[EmailMarketingTagRef] | Unset = UNSET
    zb_status: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        phone = self.phone

        locale = self.locale

        status = self.status.value

        attributes = self.attributes.to_dict()

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        erased = self.erased

        tags: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = []
            for tags_item_data in self.tags:
                tags_item = tags_item_data.to_dict()
                tags.append(tags_item)

        zb_status = self.zb_status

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
                "updated_at": updated_at,
                "erased": erased,
            }
        )
        if tags is not UNSET:
            field_dict["tags"] = tags
        if zb_status is not UNSET:
            field_dict["zb_status"] = zb_status

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_contact_attributes import EmailMarketingContactAttributes  # noqa: PLC0415
        from ..models.email_marketing_tag_ref import EmailMarketingTagRef  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        phone = d.pop("phone")

        locale = d.pop("locale")

        status = EmailMarketingContactStatus(d.pop("status"))

        attributes = EmailMarketingContactAttributes.from_dict(d.pop("attributes"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        erased = d.pop("erased")

        _tags = d.pop("tags", UNSET)
        tags: list[EmailMarketingTagRef] | Unset = UNSET
        if _tags is not UNSET:
            tags = []
            for tags_item_data in _tags:
                tags_item = EmailMarketingTagRef.from_dict(tags_item_data)

                tags.append(tags_item)

        zb_status = d.pop("zb_status", UNSET)

        email_marketing_contact_profile_contact = cls(
            id=id,
            email=email,
            phone=phone,
            locale=locale,
            status=status,
            attributes=attributes,
            created_at=created_at,
            updated_at=updated_at,
            erased=erased,
            tags=tags,
            zb_status=zb_status,
        )

        email_marketing_contact_profile_contact.additional_properties = d
        return email_marketing_contact_profile_contact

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
