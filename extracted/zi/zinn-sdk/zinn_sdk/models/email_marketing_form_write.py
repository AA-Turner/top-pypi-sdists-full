from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingFormWrite")


@_attrs_define
class EmailMarketingFormWrite:
    """On create `list_id`, `title`, `consent_text` and `sender_name` are required.

    Attributes:
        list_id (UUID | Unset):
        title (str | Unset):
        intro (str | Unset):
        button_label (str | Unset):
        consent_text (str | Unset):
        sender_name (str | Unset):
        locale (str | Unset):
        redirect_url (str | Unset): https:// only; empty for our page.
        enabled (bool | Unset):
    """

    list_id: UUID | Unset = UNSET
    title: str | Unset = UNSET
    intro: str | Unset = UNSET
    button_label: str | Unset = UNSET
    consent_text: str | Unset = UNSET
    sender_name: str | Unset = UNSET
    locale: str | Unset = UNSET
    redirect_url: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        list_id: str | Unset = UNSET
        if not isinstance(self.list_id, Unset):
            list_id = str(self.list_id)

        title = self.title

        intro = self.intro

        button_label = self.button_label

        consent_text = self.consent_text

        sender_name = self.sender_name

        locale = self.locale

        redirect_url = self.redirect_url

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if list_id is not UNSET:
            field_dict["list_id"] = list_id
        if title is not UNSET:
            field_dict["title"] = title
        if intro is not UNSET:
            field_dict["intro"] = intro
        if button_label is not UNSET:
            field_dict["button_label"] = button_label
        if consent_text is not UNSET:
            field_dict["consent_text"] = consent_text
        if sender_name is not UNSET:
            field_dict["sender_name"] = sender_name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if redirect_url is not UNSET:
            field_dict["redirect_url"] = redirect_url
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _list_id = d.pop("list_id", UNSET)
        list_id: UUID | Unset
        if isinstance(_list_id, Unset):
            list_id = UNSET
        else:
            list_id = UUID(_list_id)

        title = d.pop("title", UNSET)

        intro = d.pop("intro", UNSET)

        button_label = d.pop("button_label", UNSET)

        consent_text = d.pop("consent_text", UNSET)

        sender_name = d.pop("sender_name", UNSET)

        locale = d.pop("locale", UNSET)

        redirect_url = d.pop("redirect_url", UNSET)

        enabled = d.pop("enabled", UNSET)

        email_marketing_form_write = cls(
            list_id=list_id,
            title=title,
            intro=intro,
            button_label=button_label,
            consent_text=consent_text,
            sender_name=sender_name,
            locale=locale,
            redirect_url=redirect_url,
            enabled=enabled,
        )

        email_marketing_form_write.additional_properties = d
        return email_marketing_form_write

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
