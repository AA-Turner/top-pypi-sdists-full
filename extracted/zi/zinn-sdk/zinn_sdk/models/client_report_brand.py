from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ClientReportBrand")


@_attrs_define
class ClientReportBrand:
    """
    Attributes:
        id (UUID):
        name (str):
        agency_name (str):
        website (str):
        logo_sha256 (str):
        colour (str):
        accent (str):
        intro (str):
        footer (str):
        from_name (str):
        reply_to (str):
        reply_to_verified (bool):
        is_default (bool):
        created_at (datetime.datetime):
    """

    id: UUID
    name: str
    agency_name: str
    website: str
    logo_sha256: str
    colour: str
    accent: str
    intro: str
    footer: str
    from_name: str
    reply_to: str
    reply_to_verified: bool
    is_default: bool
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        agency_name = self.agency_name

        website = self.website

        logo_sha256 = self.logo_sha256

        colour = self.colour

        accent = self.accent

        intro = self.intro

        footer = self.footer

        from_name = self.from_name

        reply_to = self.reply_to

        reply_to_verified = self.reply_to_verified

        is_default = self.is_default

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "agency_name": agency_name,
                "website": website,
                "logo_sha256": logo_sha256,
                "colour": colour,
                "accent": accent,
                "intro": intro,
                "footer": footer,
                "from_name": from_name,
                "reply_to": reply_to,
                "reply_to_verified": reply_to_verified,
                "is_default": is_default,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        agency_name = d.pop("agency_name")

        website = d.pop("website")

        logo_sha256 = d.pop("logo_sha256")

        colour = d.pop("colour")

        accent = d.pop("accent")

        intro = d.pop("intro")

        footer = d.pop("footer")

        from_name = d.pop("from_name")

        reply_to = d.pop("reply_to")

        reply_to_verified = d.pop("reply_to_verified")

        is_default = d.pop("is_default")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        client_report_brand = cls(
            id=id,
            name=name,
            agency_name=agency_name,
            website=website,
            logo_sha256=logo_sha256,
            colour=colour,
            accent=accent,
            intro=intro,
            footer=footer,
            from_name=from_name,
            reply_to=reply_to,
            reply_to_verified=reply_to_verified,
            is_default=is_default,
            created_at=created_at,
        )

        client_report_brand.additional_properties = d
        return client_report_brand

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
