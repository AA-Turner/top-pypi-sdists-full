from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteModeSignupIntake")


@_attrs_define
class SiteModeSignupIntake:
    """
    Attributes:
        site_id (UUID):
        email (str):
        consent (bool): Must be `true` (the visitor ticked the box); anything else is a 422 and nothing is stored.
        ts (int): Unix seconds; a body older than five minutes is refused.
        locale (str | Unset):
        ip (str | Unset): The visitor's address; only a salted hash is kept, for the rate limit.
    """

    site_id: UUID
    email: str
    consent: bool
    ts: int
    locale: str | Unset = UNSET
    ip: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        email = self.email

        consent = self.consent

        ts = self.ts

        locale = self.locale

        ip = self.ip

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "email": email,
                "consent": consent,
                "ts": ts,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if ip is not UNSET:
            field_dict["ip"] = ip

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        email = d.pop("email")

        consent = d.pop("consent")

        ts = d.pop("ts")

        locale = d.pop("locale", UNSET)

        ip = d.pop("ip", UNSET)

        site_mode_signup_intake = cls(
            site_id=site_id,
            email=email,
            consent=consent,
            ts=ts,
            locale=locale,
            ip=ip,
        )

        site_mode_signup_intake.additional_properties = d
        return site_mode_signup_intake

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
