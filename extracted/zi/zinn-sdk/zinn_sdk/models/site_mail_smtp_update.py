from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_mail_smtp_update_port import SiteMailSmtpUpdatePort
from ..models.site_mail_smtp_update_tls import SiteMailSmtpUpdateTls
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteMailSmtpUpdate")


@_attrs_define
class SiteMailSmtpUpdate:
    """
    Attributes:
        host (str):
        port (SiteMailSmtpUpdatePort):
        username (str):
        from_address (str):
        tls (SiteMailSmtpUpdateTls | Unset): Defaults to `implicit` on 465 and `starttls` otherwise.
        password (str | Unset): Required the first time; omit to keep the stored one.
        enabled (bool | Unset):  Default: True.
    """

    host: str
    port: SiteMailSmtpUpdatePort
    username: str
    from_address: str
    tls: SiteMailSmtpUpdateTls | Unset = UNSET
    password: str | Unset = UNSET
    enabled: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        port = self.port.value

        username = self.username

        from_address = self.from_address

        tls: str | Unset = UNSET
        if not isinstance(self.tls, Unset):
            tls = self.tls.value

        password = self.password

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "port": port,
                "username": username,
                "from_address": from_address,
            }
        )
        if tls is not UNSET:
            field_dict["tls"] = tls
        if password is not UNSET:
            field_dict["password"] = password
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        port = SiteMailSmtpUpdatePort(d.pop("port"))

        username = d.pop("username")

        from_address = d.pop("from_address")

        _tls = d.pop("tls", UNSET)
        tls: SiteMailSmtpUpdateTls | Unset
        if isinstance(_tls, Unset):
            tls = UNSET
        else:
            tls = SiteMailSmtpUpdateTls(_tls)

        password = d.pop("password", UNSET)

        enabled = d.pop("enabled", UNSET)

        site_mail_smtp_update = cls(
            host=host,
            port=port,
            username=username,
            from_address=from_address,
            tls=tls,
            password=password,
            enabled=enabled,
        )

        site_mail_smtp_update.additional_properties = d
        return site_mail_smtp_update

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
