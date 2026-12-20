from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_social_video_body_aspect import CreateSocialVideoBodyAspect
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateSocialVideoBody")


@_attrs_define
class CreateSocialVideoBody:
    """
    Attributes:
        org_id (UUID | Unset):
        text (str | Unset):
        url (str | Unset):
        locale (str | Unset):  Default: 'en'.
        brand_name (str | Unset):
        accent (str | Unset):
        button (str | Unset):
        aspect (CreateSocialVideoBodyAspect | Unset): The clip's shape (1080x1920, 1080x1080 or 1920x1080); the credit
            price is the same. Default: CreateSocialVideoBodyAspect.VALUE_0.
    """

    org_id: UUID | Unset = UNSET
    text: str | Unset = UNSET
    url: str | Unset = UNSET
    locale: str | Unset = "en"
    brand_name: str | Unset = UNSET
    accent: str | Unset = UNSET
    button: str | Unset = UNSET
    aspect: CreateSocialVideoBodyAspect | Unset = CreateSocialVideoBodyAspect.VALUE_0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        text = self.text

        url = self.url

        locale = self.locale

        brand_name = self.brand_name

        accent = self.accent

        button = self.button

        aspect: str | Unset = UNSET
        if not isinstance(self.aspect, Unset):
            aspect = self.aspect.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if text is not UNSET:
            field_dict["text"] = text
        if url is not UNSET:
            field_dict["url"] = url
        if locale is not UNSET:
            field_dict["locale"] = locale
        if brand_name is not UNSET:
            field_dict["brand_name"] = brand_name
        if accent is not UNSET:
            field_dict["accent"] = accent
        if button is not UNSET:
            field_dict["button"] = button
        if aspect is not UNSET:
            field_dict["aspect"] = aspect

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        text = d.pop("text", UNSET)

        url = d.pop("url", UNSET)

        locale = d.pop("locale", UNSET)

        brand_name = d.pop("brand_name", UNSET)

        accent = d.pop("accent", UNSET)

        button = d.pop("button", UNSET)

        _aspect = d.pop("aspect", UNSET)
        aspect: CreateSocialVideoBodyAspect | Unset
        if isinstance(_aspect, Unset):
            aspect = UNSET
        else:
            aspect = CreateSocialVideoBodyAspect(_aspect)

        create_social_video_body = cls(
            org_id=org_id,
            text=text,
            url=url,
            locale=locale,
            brand_name=brand_name,
            accent=accent,
            button=button,
            aspect=aspect,
        )

        create_social_video_body.additional_properties = d
        return create_social_video_body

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
