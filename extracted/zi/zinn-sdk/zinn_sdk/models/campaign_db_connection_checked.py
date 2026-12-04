from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_db_connection_engine import CampaignDbConnectionEngine
from ..models.campaign_db_connection_tls_mode import CampaignDbConnectionTlsMode

if TYPE_CHECKING:
    from ..models.campaign_db_connection_check import CampaignDbConnectionCheck


T = TypeVar("T", bound="CampaignDbConnectionChecked")


@_attrs_define
class CampaignDbConnectionChecked:
    """
    Attributes:
        id (UUID):
        label (str):
        engine (CampaignDbConnectionEngine):
        host (str):
        port (int):
        database (str):
        username (str):
        tls_mode (CampaignDbConnectionTlsMode):
        has_secret (bool):
        last_checked_at (datetime.datetime | None):
        last_error (str): An error code (its refusal key is refusal.campaigns.CODE), never the server text.
        created_at (datetime.datetime):
        check (CampaignDbConnectionCheck):
    """

    id: UUID
    label: str
    engine: CampaignDbConnectionEngine
    host: str
    port: int
    database: str
    username: str
    tls_mode: CampaignDbConnectionTlsMode
    has_secret: bool
    last_checked_at: datetime.datetime | None
    last_error: str
    created_at: datetime.datetime
    check: CampaignDbConnectionCheck
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        label = self.label

        engine = self.engine.value

        host = self.host

        port = self.port

        database = self.database

        username = self.username

        tls_mode = self.tls_mode.value

        has_secret = self.has_secret

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_error = self.last_error

        created_at = self.created_at.isoformat()

        check = self.check.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "engine": engine,
                "host": host,
                "port": port,
                "database": database,
                "username": username,
                "tls_mode": tls_mode,
                "has_secret": has_secret,
                "last_checked_at": last_checked_at,
                "last_error": last_error,
                "created_at": created_at,
                "check": check,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_db_connection_check import CampaignDbConnectionCheck  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        label = d.pop("label")

        engine = CampaignDbConnectionEngine(d.pop("engine"))

        host = d.pop("host")

        port = d.pop("port")

        database = d.pop("database")

        username = d.pop("username")

        tls_mode = CampaignDbConnectionTlsMode(d.pop("tls_mode"))

        has_secret = d.pop("has_secret")

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        last_error = d.pop("last_error")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        check = CampaignDbConnectionCheck.from_dict(d.pop("check"))

        campaign_db_connection_checked = cls(
            id=id,
            label=label,
            engine=engine,
            host=host,
            port=port,
            database=database,
            username=username,
            tls_mode=tls_mode,
            has_secret=has_secret,
            last_checked_at=last_checked_at,
            last_error=last_error,
            created_at=created_at,
            check=check,
        )

        campaign_db_connection_checked.additional_properties = d
        return campaign_db_connection_checked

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
