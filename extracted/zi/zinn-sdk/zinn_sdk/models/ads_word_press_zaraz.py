from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_zaraz_connection import AdsZarazConnection
    from ..models.ads_zaraz_skipped import AdsZarazSkipped


T = TypeVar("T", bound="AdsWordPressZaraz")


@_attrs_define
class AdsWordPressZaraz:
    """
    Attributes:
        zone_names (list[str]):
        connection (AdsZarazConnection | None):
        installed_at (datetime.datetime | None):
        drift (str): The connection's drift state, empty before any install.
        hub_networks (list[str]):
        skipped (list[AdsZarazSkipped]):
        zone_consent_on (bool | None): The zone's Zaraz consent switch as last read (a check reads it); null before any
            read. The plugin's consent checkbox starts from it, as the dashboard card's does.
    """

    zone_names: list[str]
    connection: AdsZarazConnection | None
    installed_at: datetime.datetime | None
    drift: str
    hub_networks: list[str]
    skipped: list[AdsZarazSkipped]
    zone_consent_on: bool | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_zaraz_connection import AdsZarazConnection  # noqa: PLC0415

        zone_names = self.zone_names

        connection: dict[str, Any] | None
        if isinstance(self.connection, AdsZarazConnection):
            connection = self.connection.to_dict()
        else:
            connection = self.connection

        installed_at: None | str
        if isinstance(self.installed_at, datetime.datetime):
            installed_at = self.installed_at.isoformat()
        else:
            installed_at = self.installed_at

        drift = self.drift

        hub_networks = self.hub_networks

        skipped = []
        for skipped_item_data in self.skipped:
            skipped_item = skipped_item_data.to_dict()
            skipped.append(skipped_item)

        zone_consent_on: bool | None
        zone_consent_on = self.zone_consent_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "zone_names": zone_names,
                "connection": connection,
                "installed_at": installed_at,
                "drift": drift,
                "hub_networks": hub_networks,
                "skipped": skipped,
                "zone_consent_on": zone_consent_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_zaraz_connection import AdsZarazConnection  # noqa: PLC0415
        from ..models.ads_zaraz_skipped import AdsZarazSkipped  # noqa: PLC0415

        d = dict(src_dict)
        zone_names = cast(list[str], d.pop("zone_names"))

        def _parse_connection(data: object) -> AdsZarazConnection | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                connection_type_0 = AdsZarazConnection.from_dict(data)

                return connection_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsZarazConnection | None, data)

        connection = _parse_connection(d.pop("connection"))

        def _parse_installed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                installed_at_type_0 = datetime.datetime.fromisoformat(data)

                return installed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        installed_at = _parse_installed_at(d.pop("installed_at"))

        drift = d.pop("drift")

        hub_networks = cast(list[str], d.pop("hub_networks"))

        skipped = []
        _skipped = d.pop("skipped")
        for skipped_item_data in _skipped:
            skipped_item = AdsZarazSkipped.from_dict(skipped_item_data)

            skipped.append(skipped_item)

        def _parse_zone_consent_on(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        zone_consent_on = _parse_zone_consent_on(d.pop("zone_consent_on"))

        ads_word_press_zaraz = cls(
            zone_names=zone_names,
            connection=connection,
            installed_at=installed_at,
            drift=drift,
            hub_networks=hub_networks,
            skipped=skipped,
            zone_consent_on=zone_consent_on,
        )

        ads_word_press_zaraz.additional_properties = d
        return ads_word_press_zaraz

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
