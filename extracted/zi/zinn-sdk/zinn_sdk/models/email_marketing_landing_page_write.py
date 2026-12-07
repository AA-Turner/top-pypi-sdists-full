from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingLandingPageWrite")


@_attrs_define
class EmailMarketingLandingPageWrite:
    """
    Attributes:
        name (str | Unset):
        headline (str | Unset):
        body (str | Unset): Plain text; a blank line starts a paragraph.
        image_url (str | Unset): https only.
        form_id (None | Unset | UUID):
        cta_label (str | Unset):
        cta_url (str | Unset): https only.
        locale (str | Unset):
        published (bool | Unset):
    """

    name: str | Unset = UNSET
    headline: str | Unset = UNSET
    body: str | Unset = UNSET
    image_url: str | Unset = UNSET
    form_id: None | Unset | UUID = UNSET
    cta_label: str | Unset = UNSET
    cta_url: str | Unset = UNSET
    locale: str | Unset = UNSET
    published: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        headline = self.headline

        body = self.body

        image_url = self.image_url

        form_id: None | str | Unset
        if isinstance(self.form_id, Unset):
            form_id = UNSET
        elif isinstance(self.form_id, UUID):
            form_id = str(self.form_id)
        else:
            form_id = self.form_id

        cta_label = self.cta_label

        cta_url = self.cta_url

        locale = self.locale

        published = self.published

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if headline is not UNSET:
            field_dict["headline"] = headline
        if body is not UNSET:
            field_dict["body"] = body
        if image_url is not UNSET:
            field_dict["image_url"] = image_url
        if form_id is not UNSET:
            field_dict["form_id"] = form_id
        if cta_label is not UNSET:
            field_dict["cta_label"] = cta_label
        if cta_url is not UNSET:
            field_dict["cta_url"] = cta_url
        if locale is not UNSET:
            field_dict["locale"] = locale
        if published is not UNSET:
            field_dict["published"] = published

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        headline = d.pop("headline", UNSET)

        body = d.pop("body", UNSET)

        image_url = d.pop("image_url", UNSET)

        def _parse_form_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                form_id_type_0 = UUID(data)

                return form_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        form_id = _parse_form_id(d.pop("form_id", UNSET))

        cta_label = d.pop("cta_label", UNSET)

        cta_url = d.pop("cta_url", UNSET)

        locale = d.pop("locale", UNSET)

        published = d.pop("published", UNSET)

        email_marketing_landing_page_write = cls(
            name=name,
            headline=headline,
            body=body,
            image_url=image_url,
            form_id=form_id,
            cta_label=cta_label,
            cta_url=cta_url,
            locale=locale,
            published=published,
        )

        email_marketing_landing_page_write.additional_properties = d
        return email_marketing_landing_page_write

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
