from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_client_server_security import MailClientServerSecurity

T = TypeVar("T", bound="MailClientServer")


@_attrs_define
class MailClientServer:
    """One server a mail client connects to.

    Attributes:
        host (str):
        port (int):
        security (MailClientServerSecurity): How the socket is secured. `ssl` wraps the connection in TLS before the
            greeting (implicit TLS); `starttls` upgrades a plain connection. ⛔ They are not interchangeable: a client told
            the wrong one hangs rather than reporting an error, which reaches the customer as "my e-mail does not work".
    """

    host: str
    port: int
    security: MailClientServerSecurity
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        port = self.port

        security = self.security.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "port": port,
                "security": security,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        port = d.pop("port")

        security = MailClientServerSecurity(d.pop("security"))

        mail_client_server = cls(
            host=host,
            port=port,
            security=security,
        )

        mail_client_server.additional_properties = d
        return mail_client_server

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
