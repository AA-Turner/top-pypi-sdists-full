from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingForm")


@_attrs_define
class EmailMarketingForm:
    """
    Attributes:
        id (UUID):
        list_id (UUID):
        public_id (str):
        title (str):
        intro (str):
        button_label (str):
        consent_text (str):
        sender_name (str):
        locale (str):
        redirect_url (str):
        enabled (bool):
        hosted_url (str):
        embed_html (str):
        pending (int):
        confirmed (int):
        created_at (datetime.datetime | None):
    """

    id: UUID
    list_id: UUID
    public_id: str
    title: str
    intro: str
    button_label: str
    consent_text: str
    sender_name: str
    locale: str
    redirect_url: str
    enabled: bool
    hosted_url: str
    embed_html: str
    pending: int
    confirmed: int
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        list_id = str(self.list_id)

        public_id = self.public_id

        title = self.title

        intro = self.intro

        button_label = self.button_label

        consent_text = self.consent_text

        sender_name = self.sender_name

        locale = self.locale

        redirect_url = self.redirect_url

        enabled = self.enabled

        hosted_url = self.hosted_url

        embed_html = self.embed_html

        pending = self.pending

        confirmed = self.confirmed

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "list_id": list_id,
                "public_id": public_id,
                "title": title,
                "intro": intro,
                "button_label": button_label,
                "consent_text": consent_text,
                "sender_name": sender_name,
                "locale": locale,
                "redirect_url": redirect_url,
                "enabled": enabled,
                "hosted_url": hosted_url,
                "embed_html": embed_html,
                "pending": pending,
                "confirmed": confirmed,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        list_id = UUID(d.pop("list_id"))

        public_id = d.pop("public_id")

        title = d.pop("title")

        intro = d.pop("intro")

        button_label = d.pop("button_label")

        consent_text = d.pop("consent_text")

        sender_name = d.pop("sender_name")

        locale = d.pop("locale")

        redirect_url = d.pop("redirect_url")

        enabled = d.pop("enabled")

        hosted_url = d.pop("hosted_url")

        embed_html = d.pop("embed_html")

        pending = d.pop("pending")

        confirmed = d.pop("confirmed")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        email_marketing_form = cls(
            id=id,
            list_id=list_id,
            public_id=public_id,
            title=title,
            intro=intro,
            button_label=button_label,
            consent_text=consent_text,
            sender_name=sender_name,
            locale=locale,
            redirect_url=redirect_url,
            enabled=enabled,
            hosted_url=hosted_url,
            embed_html=embed_html,
            pending=pending,
            confirmed=confirmed,
            created_at=created_at,
        )

        email_marketing_form.additional_properties = d
        return email_marketing_form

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
