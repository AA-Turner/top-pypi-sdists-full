from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailAiReadinessReportBody")


@_attrs_define
class EmailAiReadinessReportBody:
    """
    Attributes:
        url (str):
        email (str):
        locale (str | Unset):
        consent (bool | Unset):  Default: False.
    """

    url: str
    email: str
    locale: str | Unset = UNSET
    consent: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        email = self.email

        locale = self.locale

        consent = self.consent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "email": email,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if consent is not UNSET:
            field_dict["consent"] = consent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        email = d.pop("email")

        locale = d.pop("locale", UNSET)

        consent = d.pop("consent", UNSET)

        email_ai_readiness_report_body = cls(
            url=url,
            email=email,
            locale=locale,
            consent=consent,
        )

        email_ai_readiness_report_body.additional_properties = d
        return email_ai_readiness_report_body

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
