from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoNoticeSiteEmail")


@_attrs_define
class SeoNoticeSiteEmail:
    """
    Attributes:
        default_on (bool):
        subject (str):
        text (str):
        html (str):
    """

    default_on: bool
    subject: str
    text: str
    html: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        default_on = self.default_on

        subject = self.subject

        text = self.text

        html = self.html

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "default_on": default_on,
                "subject": subject,
                "text": text,
                "html": html,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        default_on = d.pop("default_on")

        subject = d.pop("subject")

        text = d.pop("text")

        html = d.pop("html")

        seo_notice_site_email = cls(
            default_on=default_on,
            subject=subject,
            text=text,
            html=html,
        )

        seo_notice_site_email.additional_properties = d
        return seo_notice_site_email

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
