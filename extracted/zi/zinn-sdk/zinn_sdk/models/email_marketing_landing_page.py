from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingLandingPage")


@_attrs_define
class EmailMarketingLandingPage:
    """
    Attributes:
        id (UUID):
        public_id (str):
        name (str):
        headline (str):
        body (str):
        image_url (str):
        form_id (None | UUID):
        cta_label (str):
        cta_url (str):
        locale (str):
        published (bool):
        public_url (str):
        views (int):
        signups (int):
        created_at (datetime.datetime | None):
    """

    id: UUID
    public_id: str
    name: str
    headline: str
    body: str
    image_url: str
    form_id: None | UUID
    cta_label: str
    cta_url: str
    locale: str
    published: bool
    public_url: str
    views: int
    signups: int
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        public_id = self.public_id

        name = self.name

        headline = self.headline

        body = self.body

        image_url = self.image_url

        form_id: None | str
        if isinstance(self.form_id, UUID):
            form_id = str(self.form_id)
        else:
            form_id = self.form_id

        cta_label = self.cta_label

        cta_url = self.cta_url

        locale = self.locale

        published = self.published

        public_url = self.public_url

        views = self.views

        signups = self.signups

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
                "public_id": public_id,
                "name": name,
                "headline": headline,
                "body": body,
                "image_url": image_url,
                "form_id": form_id,
                "cta_label": cta_label,
                "cta_url": cta_url,
                "locale": locale,
                "published": published,
                "public_url": public_url,
                "views": views,
                "signups": signups,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        public_id = d.pop("public_id")

        name = d.pop("name")

        headline = d.pop("headline")

        body = d.pop("body")

        image_url = d.pop("image_url")

        def _parse_form_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                form_id_type_0 = UUID(data)

                return form_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        form_id = _parse_form_id(d.pop("form_id"))

        cta_label = d.pop("cta_label")

        cta_url = d.pop("cta_url")

        locale = d.pop("locale")

        published = d.pop("published")

        public_url = d.pop("public_url")

        views = d.pop("views")

        signups = d.pop("signups")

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

        email_marketing_landing_page = cls(
            id=id,
            public_id=public_id,
            name=name,
            headline=headline,
            body=body,
            image_url=image_url,
            form_id=form_id,
            cta_label=cta_label,
            cta_url=cta_url,
            locale=locale,
            published=published,
            public_url=public_url,
            views=views,
            signups=signups,
            created_at=created_at,
        )

        email_marketing_landing_page.additional_properties = d
        return email_marketing_landing_page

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
