from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_zaraz_drift import AdsZarazDrift
    from ..models.ads_zaraz_skipped import AdsZarazSkipped
    from ..models.ads_zaraz_sync_networks_item import AdsZarazSyncNetworksItem
    from ..models.ads_zaraz_version import AdsZarazVersion


T = TypeVar("T", bound="AdsZarazSync")


@_attrs_define
class AdsZarazSync:
    """
    Attributes:
        connection_id (UUID):
        drift (AdsZarazDrift):
        undo_days (int):
        versions (list[AdsZarazVersion]):
        installed_at (datetime.datetime | None | Unset):
        consent_on (bool | Unset):
        zone_consent_on (bool | None | Unset): Whether the zone's Zaraz consent banner is on, from the newest read or
            write (stored on every read, installed or not, so it is known before the first install once the card has read
            the zone); null before anything was read. The consent checkbox starts from it.
        drift_checked_at (datetime.datetime | None | Unset):
        hub_version (int | Unset):
        networks (list[AdsZarazSyncNetworksItem] | Unset):
        skipped (list[AdsZarazSkipped] | Unset):
    """

    connection_id: UUID
    drift: AdsZarazDrift
    undo_days: int
    versions: list[AdsZarazVersion]
    installed_at: datetime.datetime | None | Unset = UNSET
    consent_on: bool | Unset = UNSET
    zone_consent_on: bool | None | Unset = UNSET
    drift_checked_at: datetime.datetime | None | Unset = UNSET
    hub_version: int | Unset = UNSET
    networks: list[AdsZarazSyncNetworksItem] | Unset = UNSET
    skipped: list[AdsZarazSkipped] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        drift = self.drift.to_dict()

        undo_days = self.undo_days

        versions = []
        for versions_item_data in self.versions:
            versions_item = versions_item_data.to_dict()
            versions.append(versions_item)

        installed_at: None | str | Unset
        if isinstance(self.installed_at, Unset):
            installed_at = UNSET
        elif isinstance(self.installed_at, datetime.datetime):
            installed_at = self.installed_at.isoformat()
        else:
            installed_at = self.installed_at

        consent_on = self.consent_on

        zone_consent_on: bool | None | Unset
        if isinstance(self.zone_consent_on, Unset):
            zone_consent_on = UNSET
        else:
            zone_consent_on = self.zone_consent_on

        drift_checked_at: None | str | Unset
        if isinstance(self.drift_checked_at, Unset):
            drift_checked_at = UNSET
        elif isinstance(self.drift_checked_at, datetime.datetime):
            drift_checked_at = self.drift_checked_at.isoformat()
        else:
            drift_checked_at = self.drift_checked_at

        hub_version = self.hub_version

        networks: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.networks, Unset):
            networks = []
            for networks_item_data in self.networks:
                networks_item = networks_item_data.to_dict()
                networks.append(networks_item)

        skipped: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.skipped, Unset):
            skipped = []
            for skipped_item_data in self.skipped:
                skipped_item = skipped_item_data.to_dict()
                skipped.append(skipped_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "drift": drift,
                "undo_days": undo_days,
                "versions": versions,
            }
        )
        if installed_at is not UNSET:
            field_dict["installed_at"] = installed_at
        if consent_on is not UNSET:
            field_dict["consent_on"] = consent_on
        if zone_consent_on is not UNSET:
            field_dict["zone_consent_on"] = zone_consent_on
        if drift_checked_at is not UNSET:
            field_dict["drift_checked_at"] = drift_checked_at
        if hub_version is not UNSET:
            field_dict["hub_version"] = hub_version
        if networks is not UNSET:
            field_dict["networks"] = networks
        if skipped is not UNSET:
            field_dict["skipped"] = skipped

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_zaraz_drift import AdsZarazDrift  # noqa: PLC0415
        from ..models.ads_zaraz_skipped import AdsZarazSkipped  # noqa: PLC0415
        from ..models.ads_zaraz_sync_networks_item import AdsZarazSyncNetworksItem  # noqa: PLC0415
        from ..models.ads_zaraz_version import AdsZarazVersion  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        drift = AdsZarazDrift.from_dict(d.pop("drift"))

        undo_days = d.pop("undo_days")

        versions = []
        _versions = d.pop("versions")
        for versions_item_data in _versions:
            versions_item = AdsZarazVersion.from_dict(versions_item_data)

            versions.append(versions_item)

        def _parse_installed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                installed_at_type_0 = datetime.datetime.fromisoformat(data)

                return installed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        installed_at = _parse_installed_at(d.pop("installed_at", UNSET))

        consent_on = d.pop("consent_on", UNSET)

        def _parse_zone_consent_on(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        zone_consent_on = _parse_zone_consent_on(d.pop("zone_consent_on", UNSET))

        def _parse_drift_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                drift_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return drift_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        drift_checked_at = _parse_drift_checked_at(d.pop("drift_checked_at", UNSET))

        hub_version = d.pop("hub_version", UNSET)

        _networks = d.pop("networks", UNSET)
        networks: list[AdsZarazSyncNetworksItem] | Unset = UNSET
        if _networks is not UNSET:
            networks = []
            for networks_item_data in _networks:
                networks_item = AdsZarazSyncNetworksItem.from_dict(networks_item_data)

                networks.append(networks_item)

        _skipped = d.pop("skipped", UNSET)
        skipped: list[AdsZarazSkipped] | Unset = UNSET
        if _skipped is not UNSET:
            skipped = []
            for skipped_item_data in _skipped:
                skipped_item = AdsZarazSkipped.from_dict(skipped_item_data)

                skipped.append(skipped_item)

        ads_zaraz_sync = cls(
            connection_id=connection_id,
            drift=drift,
            undo_days=undo_days,
            versions=versions,
            installed_at=installed_at,
            consent_on=consent_on,
            zone_consent_on=zone_consent_on,
            drift_checked_at=drift_checked_at,
            hub_version=hub_version,
            networks=networks,
            skipped=skipped,
        )

        ads_zaraz_sync.additional_properties = d
        return ads_zaraz_sync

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
