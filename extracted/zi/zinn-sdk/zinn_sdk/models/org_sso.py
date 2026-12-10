from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.org_sso_broker_type_0 import OrgSsoBrokerType0
    from ..models.org_sso_connection_type_0 import OrgSsoConnectionType0
    from ..models.org_sso_service_provider import OrgSsoServiceProvider


T = TypeVar("T", bound="OrgSso")


@_attrs_define
class OrgSso:
    """An org's SAML sign-on and the service-provider URLs to register (DAY-1005).

    Attributes:
        configured (bool):
        service_provider (OrgSsoServiceProvider):
        sign_in_url (str): The org's own sign-in link.
        connection (None | OrgSsoConnectionType0):
        broker (None | OrgSsoBrokerType0): What the identity broker holds right now, read back.
    """

    configured: bool
    service_provider: OrgSsoServiceProvider
    sign_in_url: str
    connection: None | OrgSsoConnectionType0
    broker: None | OrgSsoBrokerType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.org_sso_broker_type_0 import OrgSsoBrokerType0  # noqa: PLC0415
        from ..models.org_sso_connection_type_0 import OrgSsoConnectionType0  # noqa: PLC0415

        configured = self.configured

        service_provider = self.service_provider.to_dict()

        sign_in_url = self.sign_in_url

        connection: dict[str, Any] | None
        if isinstance(self.connection, OrgSsoConnectionType0):
            connection = self.connection.to_dict()
        else:
            connection = self.connection

        broker: dict[str, Any] | None
        if isinstance(self.broker, OrgSsoBrokerType0):
            broker = self.broker.to_dict()
        else:
            broker = self.broker

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "service_provider": service_provider,
                "sign_in_url": sign_in_url,
                "connection": connection,
                "broker": broker,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.org_sso_broker_type_0 import OrgSsoBrokerType0  # noqa: PLC0415
        from ..models.org_sso_connection_type_0 import OrgSsoConnectionType0  # noqa: PLC0415
        from ..models.org_sso_service_provider import OrgSsoServiceProvider  # noqa: PLC0415

        d = dict(src_dict)
        configured = d.pop("configured")

        service_provider = OrgSsoServiceProvider.from_dict(d.pop("service_provider"))

        sign_in_url = d.pop("sign_in_url")

        def _parse_connection(data: object) -> None | OrgSsoConnectionType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                connection_type_0 = OrgSsoConnectionType0.from_dict(data)

                return connection_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrgSsoConnectionType0, data)

        connection = _parse_connection(d.pop("connection"))

        def _parse_broker(data: object) -> None | OrgSsoBrokerType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                broker_type_0 = OrgSsoBrokerType0.from_dict(data)

                return broker_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrgSsoBrokerType0, data)

        broker = _parse_broker(d.pop("broker"))

        org_sso = cls(
            configured=configured,
            service_provider=service_provider,
            sign_in_url=sign_in_url,
            connection=connection,
            broker=broker,
        )

        org_sso.additional_properties = d
        return org_sso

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
