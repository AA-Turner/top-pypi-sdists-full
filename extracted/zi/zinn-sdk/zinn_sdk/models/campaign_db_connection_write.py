from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_db_connection_write_engine import CampaignDbConnectionWriteEngine
from ..models.campaign_db_connection_write_tls_mode import CampaignDbConnectionWriteTlsMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignDbConnectionWrite")


@_attrs_define
class CampaignDbConnectionWrite:
    """
    Attributes:
        engine (CampaignDbConnectionWriteEngine):
        host (str):
        database (str):
        username (str):
        password (str):
        label (str | Unset):
        port (int | Unset): Default 3306 (MySQL) or 5432 (PostgreSQL).
        tls_mode (CampaignDbConnectionWriteTlsMode | Unset):  Default: CampaignDbConnectionWriteTlsMode.REQUIRE.
    """

    engine: CampaignDbConnectionWriteEngine
    host: str
    database: str
    username: str
    password: str
    label: str | Unset = UNSET
    port: int | Unset = UNSET
    tls_mode: CampaignDbConnectionWriteTlsMode | Unset = CampaignDbConnectionWriteTlsMode.REQUIRE
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        engine = self.engine.value

        host = self.host

        database = self.database

        username = self.username

        password = self.password

        label = self.label

        port = self.port

        tls_mode: str | Unset = UNSET
        if not isinstance(self.tls_mode, Unset):
            tls_mode = self.tls_mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "engine": engine,
                "host": host,
                "database": database,
                "username": username,
                "password": password,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if port is not UNSET:
            field_dict["port"] = port
        if tls_mode is not UNSET:
            field_dict["tls_mode"] = tls_mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        engine = CampaignDbConnectionWriteEngine(d.pop("engine"))

        host = d.pop("host")

        database = d.pop("database")

        username = d.pop("username")

        password = d.pop("password")

        label = d.pop("label", UNSET)

        port = d.pop("port", UNSET)

        _tls_mode = d.pop("tls_mode", UNSET)
        tls_mode: CampaignDbConnectionWriteTlsMode | Unset
        if isinstance(_tls_mode, Unset):
            tls_mode = UNSET
        else:
            tls_mode = CampaignDbConnectionWriteTlsMode(_tls_mode)

        campaign_db_connection_write = cls(
            engine=engine,
            host=host,
            database=database,
            username=username,
            password=password,
            label=label,
            port=port,
            tls_mode=tls_mode,
        )

        campaign_db_connection_write.additional_properties = d
        return campaign_db_connection_write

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
