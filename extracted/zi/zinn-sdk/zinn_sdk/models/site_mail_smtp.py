from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_mail_smtp_port import SiteMailSmtpPort
from ..models.site_mail_smtp_status import SiteMailSmtpStatus
from ..models.site_mail_smtp_tls import SiteMailSmtpTls
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteMailSmtp")


@_attrs_define
class SiteMailSmtp:
    """A site's own SMTP server for its website mail. Never carries the password.

    Attributes:
        configured (bool):
        host (str | Unset):  Example: smtp.gmail.com.
        port (SiteMailSmtpPort | Unset):
        tls (SiteMailSmtpTls | Unset):
        username (str | Unset):
        from_address (str | Unset):
        enabled (bool | Unset):
        status (SiteMailSmtpStatus | Unset):
        last_error (str | Unset): A code: auth, tls, unreachable, unsupported, password_unreadable, server, or empty.
        proven_at (datetime.datetime | None | Unset):
        updated_at (datetime.datetime | None | Unset):
    """

    configured: bool
    host: str | Unset = UNSET
    port: SiteMailSmtpPort | Unset = UNSET
    tls: SiteMailSmtpTls | Unset = UNSET
    username: str | Unset = UNSET
    from_address: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    status: SiteMailSmtpStatus | Unset = UNSET
    last_error: str | Unset = UNSET
    proven_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        configured = self.configured

        host = self.host

        port: int | Unset = UNSET
        if not isinstance(self.port, Unset):
            port = self.port.value

        tls: str | Unset = UNSET
        if not isinstance(self.tls, Unset):
            tls = self.tls.value

        username = self.username

        from_address = self.from_address

        enabled = self.enabled

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        last_error = self.last_error

        proven_at: None | str | Unset
        if isinstance(self.proven_at, Unset):
            proven_at = UNSET
        elif isinstance(self.proven_at, datetime.datetime):
            proven_at = self.proven_at.isoformat()
        else:
            proven_at = self.proven_at

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
            }
        )
        if host is not UNSET:
            field_dict["host"] = host
        if port is not UNSET:
            field_dict["port"] = port
        if tls is not UNSET:
            field_dict["tls"] = tls
        if username is not UNSET:
            field_dict["username"] = username
        if from_address is not UNSET:
            field_dict["from_address"] = from_address
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if status is not UNSET:
            field_dict["status"] = status
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if proven_at is not UNSET:
            field_dict["proven_at"] = proven_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        configured = d.pop("configured")

        host = d.pop("host", UNSET)

        _port = d.pop("port", UNSET)
        port: SiteMailSmtpPort | Unset
        if isinstance(_port, Unset):
            port = UNSET
        else:
            port = SiteMailSmtpPort(_port)

        _tls = d.pop("tls", UNSET)
        tls: SiteMailSmtpTls | Unset
        if isinstance(_tls, Unset):
            tls = UNSET
        else:
            tls = SiteMailSmtpTls(_tls)

        username = d.pop("username", UNSET)

        from_address = d.pop("from_address", UNSET)

        enabled = d.pop("enabled", UNSET)

        _status = d.pop("status", UNSET)
        status: SiteMailSmtpStatus | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = SiteMailSmtpStatus(_status)

        last_error = d.pop("last_error", UNSET)

        def _parse_proven_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proven_at_type_0 = datetime.datetime.fromisoformat(data)

                return proven_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        proven_at = _parse_proven_at(d.pop("proven_at", UNSET))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        site_mail_smtp = cls(
            configured=configured,
            host=host,
            port=port,
            tls=tls,
            username=username,
            from_address=from_address,
            enabled=enabled,
            status=status,
            last_error=last_error,
            proven_at=proven_at,
            updated_at=updated_at,
        )

        site_mail_smtp.additional_properties = d
        return site_mail_smtp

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
