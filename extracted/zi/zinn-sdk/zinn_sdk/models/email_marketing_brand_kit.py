from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_brand_kit_status import EmailMarketingBrandKitStatus

T = TypeVar("T", bound="EmailMarketingBrandKit")


@_attrs_define
class EmailMarketingBrandKit:
    """
    Attributes:
        source_url (str): The website the kit was last read from.
        name (str):
        logo_url (str): An absolute https:// address, or empty.
        primary_color (str): #rrggbb, or empty.
        accent_color (str): #rrggbb, or empty.
        font (str):
        voice (str): How the business writes; given to the AI writer.
        apply_to_emails (bool):
        status (EmailMarketingBrandKitStatus):
        status_code (str): Why a read failed (siteUnreadable), else empty.
        read_at (datetime.datetime | None):
        updated_at (datetime.datetime | None):
    """

    source_url: str
    name: str
    logo_url: str
    primary_color: str
    accent_color: str
    font: str
    voice: str
    apply_to_emails: bool
    status: EmailMarketingBrandKitStatus
    status_code: str
    read_at: datetime.datetime | None
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_url = self.source_url

        name = self.name

        logo_url = self.logo_url

        primary_color = self.primary_color

        accent_color = self.accent_color

        font = self.font

        voice = self.voice

        apply_to_emails = self.apply_to_emails

        status = self.status.value

        status_code = self.status_code

        read_at: None | str
        if isinstance(self.read_at, datetime.datetime):
            read_at = self.read_at.isoformat()
        else:
            read_at = self.read_at

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_url": source_url,
                "name": name,
                "logo_url": logo_url,
                "primary_color": primary_color,
                "accent_color": accent_color,
                "font": font,
                "voice": voice,
                "apply_to_emails": apply_to_emails,
                "status": status,
                "status_code": status_code,
                "read_at": read_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_url = d.pop("source_url")

        name = d.pop("name")

        logo_url = d.pop("logo_url")

        primary_color = d.pop("primary_color")

        accent_color = d.pop("accent_color")

        font = d.pop("font")

        voice = d.pop("voice")

        apply_to_emails = d.pop("apply_to_emails")

        status = EmailMarketingBrandKitStatus(d.pop("status"))

        status_code = d.pop("status_code")

        def _parse_read_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                read_at_type_0 = datetime.datetime.fromisoformat(data)

                return read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        read_at = _parse_read_at(d.pop("read_at"))

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        email_marketing_brand_kit = cls(
            source_url=source_url,
            name=name,
            logo_url=logo_url,
            primary_color=primary_color,
            accent_color=accent_color,
            font=font,
            voice=voice,
            apply_to_emails=apply_to_emails,
            status=status,
            status_code=status_code,
            read_at=read_at,
            updated_at=updated_at,
        )

        email_marketing_brand_kit.additional_properties = d
        return email_marketing_brand_kit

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
