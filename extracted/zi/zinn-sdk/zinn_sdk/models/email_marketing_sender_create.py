from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_create_data_location import EmailMarketingSenderCreateDataLocation
from ..models.email_marketing_sender_create_kind import EmailMarketingSenderCreateKind
from ..models.email_marketing_sender_create_port import EmailMarketingSenderCreatePort
from ..models.email_marketing_sender_create_tls import EmailMarketingSenderCreateTls
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingSenderCreate")


@_attrs_define
class EmailMarketingSenderCreate:
    """Send `provider` (a `sender-providers` slug) and the fields its catalogue row lists in `fields`; the row decides
    `kind`, and a mailbox provider's SMTP host, port and TLS come from the row. Without `provider`, `kind` is `pool`
    (name and from address only) or `smtp` (`host`, `username` and `password` required). A missing or malformed field
    for the chosen provider is refused by name (`refusal.campaigns.providerField`). Every secret (`password`, `api_key`,
    `api_secret`, `access_key_id`, `secret_access_key`) goes to the secret store and is never returned; `region`,
    `domain` and `message_stream` are kept as the connection's `settings`. `kind: managed` (Zinn® managed delivery,
    docs/1052 §3.2e) needs only `name` and `from_address`: the From domain is created at our sending provider and its
    records are returned on the sender's `managed` object; `data_location` picks EU (held until the EU route opens) or
    Global, and defaults to the billing country's. Refused with `refusal.campaigns.managedNotOpen` when the line is not
    open to the organisation and `refusal.campaigns.managedDataLocation` for any other location.

        Attributes:
            name (str):
            from_address (str):
            data_location (EmailMarketingSenderCreateDataLocation | Unset): Managed senders only.
            kind (EmailMarketingSenderCreateKind | Unset):
            provider (str | Unset): A slug from GET /v1/email-marketing/sender-providers.
            host (str | Unset):
            port (EmailMarketingSenderCreatePort | Unset):  Default: EmailMarketingSenderCreatePort.VALUE_587.
            tls (EmailMarketingSenderCreateTls | Unset):
            username (str | Unset):
            password (str | Unset):
            region (str | Unset):
            domain (str | Unset):
            message_stream (str | Unset):
            api_key (str | Unset):
            api_secret (str | Unset):
            access_key_id (str | Unset):
            secret_access_key (str | Unset):
    """

    name: str
    from_address: str
    data_location: EmailMarketingSenderCreateDataLocation | Unset = UNSET
    kind: EmailMarketingSenderCreateKind | Unset = UNSET
    provider: str | Unset = UNSET
    host: str | Unset = UNSET
    port: EmailMarketingSenderCreatePort | Unset = EmailMarketingSenderCreatePort.VALUE_587
    tls: EmailMarketingSenderCreateTls | Unset = UNSET
    username: str | Unset = UNSET
    password: str | Unset = UNSET
    region: str | Unset = UNSET
    domain: str | Unset = UNSET
    message_stream: str | Unset = UNSET
    api_key: str | Unset = UNSET
    api_secret: str | Unset = UNSET
    access_key_id: str | Unset = UNSET
    secret_access_key: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        from_address = self.from_address

        data_location: str | Unset = UNSET
        if not isinstance(self.data_location, Unset):
            data_location = self.data_location.value

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        provider = self.provider

        host = self.host

        port: int | Unset = UNSET
        if not isinstance(self.port, Unset):
            port = self.port.value

        tls: str | Unset = UNSET
        if not isinstance(self.tls, Unset):
            tls = self.tls.value

        username = self.username

        password = self.password

        region = self.region

        domain = self.domain

        message_stream = self.message_stream

        api_key = self.api_key

        api_secret = self.api_secret

        access_key_id = self.access_key_id

        secret_access_key = self.secret_access_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "from_address": from_address,
            }
        )
        if data_location is not UNSET:
            field_dict["data_location"] = data_location
        if kind is not UNSET:
            field_dict["kind"] = kind
        if provider is not UNSET:
            field_dict["provider"] = provider
        if host is not UNSET:
            field_dict["host"] = host
        if port is not UNSET:
            field_dict["port"] = port
        if tls is not UNSET:
            field_dict["tls"] = tls
        if username is not UNSET:
            field_dict["username"] = username
        if password is not UNSET:
            field_dict["password"] = password
        if region is not UNSET:
            field_dict["region"] = region
        if domain is not UNSET:
            field_dict["domain"] = domain
        if message_stream is not UNSET:
            field_dict["message_stream"] = message_stream
        if api_key is not UNSET:
            field_dict["api_key"] = api_key
        if api_secret is not UNSET:
            field_dict["api_secret"] = api_secret
        if access_key_id is not UNSET:
            field_dict["access_key_id"] = access_key_id
        if secret_access_key is not UNSET:
            field_dict["secret_access_key"] = secret_access_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        from_address = d.pop("from_address")

        _data_location = d.pop("data_location", UNSET)
        data_location: EmailMarketingSenderCreateDataLocation | Unset
        if isinstance(_data_location, Unset):
            data_location = UNSET
        else:
            data_location = EmailMarketingSenderCreateDataLocation(_data_location)

        _kind = d.pop("kind", UNSET)
        kind: EmailMarketingSenderCreateKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = EmailMarketingSenderCreateKind(_kind)

        provider = d.pop("provider", UNSET)

        host = d.pop("host", UNSET)

        _port = d.pop("port", UNSET)
        port: EmailMarketingSenderCreatePort | Unset
        if isinstance(_port, Unset):
            port = UNSET
        else:
            port = EmailMarketingSenderCreatePort(_port)

        _tls = d.pop("tls", UNSET)
        tls: EmailMarketingSenderCreateTls | Unset
        if isinstance(_tls, Unset):
            tls = UNSET
        else:
            tls = EmailMarketingSenderCreateTls(_tls)

        username = d.pop("username", UNSET)

        password = d.pop("password", UNSET)

        region = d.pop("region", UNSET)

        domain = d.pop("domain", UNSET)

        message_stream = d.pop("message_stream", UNSET)

        api_key = d.pop("api_key", UNSET)

        api_secret = d.pop("api_secret", UNSET)

        access_key_id = d.pop("access_key_id", UNSET)

        secret_access_key = d.pop("secret_access_key", UNSET)

        email_marketing_sender_create = cls(
            name=name,
            from_address=from_address,
            data_location=data_location,
            kind=kind,
            provider=provider,
            host=host,
            port=port,
            tls=tls,
            username=username,
            password=password,
            region=region,
            domain=domain,
            message_stream=message_stream,
            api_key=api_key,
            api_secret=api_secret,
            access_key_id=access_key_id,
            secret_access_key=secret_access_key,
        )

        email_marketing_sender_create.additional_properties = d
        return email_marketing_sender_create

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
