from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_kind import EmailMarketingSenderKind
from ..models.email_marketing_sender_status import EmailMarketingSenderStatus

if TYPE_CHECKING:
    from ..models.email_marketing_sender_dkim_record_type_0 import EmailMarketingSenderDkimRecordType0
    from ..models.email_marketing_sender_health import EmailMarketingSenderHealth
    from ..models.email_marketing_sender_managed_type_0 import EmailMarketingSenderManagedType0
    from ..models.email_marketing_sender_settings import EmailMarketingSenderSettings
    from ..models.email_marketing_sender_status_detail_refusal_type_0 import (
        EmailMarketingSenderStatusDetailRefusalType0,
    )


T = TypeVar("T", bound="EmailMarketingSender")


@_attrs_define
class EmailMarketingSender:
    """
    Attributes:
        id (UUID):
        kind (EmailMarketingSenderKind):
        provider (str): The catalogue slug; empty for a connection made before the catalogue.
        managed (EmailMarketingSenderManagedType0 | None): `kind: managed` only (docs/1052 §3.2e): the sending domain at
            our provider, the DNS records to publish, and its warm-up ramp. `held` = the EU route is waiting for approval;
            the domain is saved and nothing is sent until it opens. Null for every other kind.
        settings (EmailMarketingSenderSettings): The provider's non-secret settings (`region`, `domain`,
            `message_stream`); never a secret.
        health (EmailMarketingSenderHealth | None): The sending domain's latest DNS + reputation reading; null for pool
            and before the first check.
        name (str):
        host (str):
        port (int):
        tls (str):
        username (str):
        from_address (str):
        status (EmailMarketingSenderStatus):
        status_detail (str):
        status_detail_refusal (EmailMarketingSenderStatusDetailRefusalType0 | None): The catalogue form of
            `status_detail` when the sender check wrote it: a `refusal.campaigns.verify*` `key` plus its `params`, so the
            dashboard renders the sentence in the reader's language. Null when `status_detail` is empty or not a sentence
            the check writes; show `status_detail` as given then.
        verified_at (datetime.datetime | None):
        created_at (datetime.datetime):
        dkim_record (EmailMarketingSenderDkimRecordType0 | None): Pool senders only (kind pool, docs/1052 §10b): the TXT
            record the From domain publishes so Zinn® sending can DKIM-sign as that domain. The selector is per
            organisation. Null for your own SMTP, or when the key could not be read.
    """

    id: UUID
    kind: EmailMarketingSenderKind
    provider: str
    managed: EmailMarketingSenderManagedType0 | None
    settings: EmailMarketingSenderSettings
    health: EmailMarketingSenderHealth | None
    name: str
    host: str
    port: int
    tls: str
    username: str
    from_address: str
    status: EmailMarketingSenderStatus
    status_detail: str
    status_detail_refusal: EmailMarketingSenderStatusDetailRefusalType0 | None
    verified_at: datetime.datetime | None
    created_at: datetime.datetime
    dkim_record: EmailMarketingSenderDkimRecordType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_sender_dkim_record_type_0 import EmailMarketingSenderDkimRecordType0  # noqa: PLC0415
        from ..models.email_marketing_sender_health import EmailMarketingSenderHealth  # noqa: PLC0415
        from ..models.email_marketing_sender_managed_type_0 import EmailMarketingSenderManagedType0  # noqa: PLC0415
        from ..models.email_marketing_sender_status_detail_refusal_type_0 import (
            EmailMarketingSenderStatusDetailRefusalType0,  # noqa: PLC0415
        )

        id = str(self.id)

        kind = self.kind.value

        provider = self.provider

        managed: dict[str, Any] | None
        if isinstance(self.managed, EmailMarketingSenderManagedType0):
            managed = self.managed.to_dict()
        else:
            managed = self.managed

        settings = self.settings.to_dict()

        health: dict[str, Any] | None
        if isinstance(self.health, EmailMarketingSenderHealth):
            health = self.health.to_dict()
        else:
            health = self.health

        name = self.name

        host = self.host

        port = self.port

        tls = self.tls

        username = self.username

        from_address = self.from_address

        status = self.status.value

        status_detail = self.status_detail

        status_detail_refusal: dict[str, Any] | None
        if isinstance(self.status_detail_refusal, EmailMarketingSenderStatusDetailRefusalType0):
            status_detail_refusal = self.status_detail_refusal.to_dict()
        else:
            status_detail_refusal = self.status_detail_refusal

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        created_at = self.created_at.isoformat()

        dkim_record: dict[str, Any] | None
        if isinstance(self.dkim_record, EmailMarketingSenderDkimRecordType0):
            dkim_record = self.dkim_record.to_dict()
        else:
            dkim_record = self.dkim_record

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "provider": provider,
                "managed": managed,
                "settings": settings,
                "health": health,
                "name": name,
                "host": host,
                "port": port,
                "tls": tls,
                "username": username,
                "from_address": from_address,
                "status": status,
                "status_detail": status_detail,
                "status_detail_refusal": status_detail_refusal,
                "verified_at": verified_at,
                "created_at": created_at,
                "dkim_record": dkim_record,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender_dkim_record_type_0 import EmailMarketingSenderDkimRecordType0  # noqa: PLC0415
        from ..models.email_marketing_sender_health import EmailMarketingSenderHealth  # noqa: PLC0415
        from ..models.email_marketing_sender_managed_type_0 import EmailMarketingSenderManagedType0  # noqa: PLC0415
        from ..models.email_marketing_sender_settings import EmailMarketingSenderSettings  # noqa: PLC0415
        from ..models.email_marketing_sender_status_detail_refusal_type_0 import (
            EmailMarketingSenderStatusDetailRefusalType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = EmailMarketingSenderKind(d.pop("kind"))

        provider = d.pop("provider")

        def _parse_managed(data: object) -> EmailMarketingSenderManagedType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                managed_type_0 = EmailMarketingSenderManagedType0.from_dict(data)

                return managed_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderManagedType0 | None, data)

        managed = _parse_managed(d.pop("managed"))

        settings = EmailMarketingSenderSettings.from_dict(d.pop("settings"))

        def _parse_health(data: object) -> EmailMarketingSenderHealth | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                health_type_1 = EmailMarketingSenderHealth.from_dict(data)

                return health_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderHealth | None, data)

        health = _parse_health(d.pop("health"))

        name = d.pop("name")

        host = d.pop("host")

        port = d.pop("port")

        tls = d.pop("tls")

        username = d.pop("username")

        from_address = d.pop("from_address")

        status = EmailMarketingSenderStatus(d.pop("status"))

        status_detail = d.pop("status_detail")

        def _parse_status_detail_refusal(data: object) -> EmailMarketingSenderStatusDetailRefusalType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                status_detail_refusal_type_0 = EmailMarketingSenderStatusDetailRefusalType0.from_dict(data)

                return status_detail_refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderStatusDetailRefusalType0 | None, data)

        status_detail_refusal = _parse_status_detail_refusal(d.pop("status_detail_refusal"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_dkim_record(data: object) -> EmailMarketingSenderDkimRecordType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                dkim_record_type_0 = EmailMarketingSenderDkimRecordType0.from_dict(data)

                return dkim_record_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderDkimRecordType0 | None, data)

        dkim_record = _parse_dkim_record(d.pop("dkim_record"))

        email_marketing_sender = cls(
            id=id,
            kind=kind,
            provider=provider,
            managed=managed,
            settings=settings,
            health=health,
            name=name,
            host=host,
            port=port,
            tls=tls,
            username=username,
            from_address=from_address,
            status=status,
            status_detail=status_detail,
            status_detail_refusal=status_detail_refusal,
            verified_at=verified_at,
            created_at=created_at,
            dkim_record=dkim_record,
        )

        email_marketing_sender.additional_properties = d
        return email_marketing_sender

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
