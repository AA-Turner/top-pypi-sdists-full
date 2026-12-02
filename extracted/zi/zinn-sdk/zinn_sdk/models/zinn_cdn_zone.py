from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_cdn_zone_state import ZinnCdnZoneState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.zinn_cdn_zone_month import ZinnCdnZoneMonth


T = TypeVar("T", bound="ZinnCdnZone")


@_attrs_define
class ZinnCdnZone:
    """
    Attributes:
        id (UUID):
        state (ZinnCdnZoneState):
        site_host (str):
        origin_url (str):
        hostname (str): `<zone>.b-cdn.net` — what static asset URLs are rewritten to.
        connection_id (UUID):
        enabled_at (datetime.datetime):
        month (ZinnCdnZoneMonth):
        disabled_at (datetime.datetime | None | Unset):
        metered_through (datetime.date | None | Unset): The last UTC day billed.
    """

    id: UUID
    state: ZinnCdnZoneState
    site_host: str
    origin_url: str
    hostname: str
    connection_id: UUID
    enabled_at: datetime.datetime
    month: ZinnCdnZoneMonth
    disabled_at: datetime.datetime | None | Unset = UNSET
    metered_through: datetime.date | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        state = self.state.value

        site_host = self.site_host

        origin_url = self.origin_url

        hostname = self.hostname

        connection_id = str(self.connection_id)

        enabled_at = self.enabled_at.isoformat()

        month = self.month.to_dict()

        disabled_at: None | str | Unset
        if isinstance(self.disabled_at, Unset):
            disabled_at = UNSET
        elif isinstance(self.disabled_at, datetime.datetime):
            disabled_at = self.disabled_at.isoformat()
        else:
            disabled_at = self.disabled_at

        metered_through: None | str | Unset
        if isinstance(self.metered_through, Unset):
            metered_through = UNSET
        elif isinstance(self.metered_through, datetime.date):
            metered_through = self.metered_through.isoformat()
        else:
            metered_through = self.metered_through

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "state": state,
                "site_host": site_host,
                "origin_url": origin_url,
                "hostname": hostname,
                "connection_id": connection_id,
                "enabled_at": enabled_at,
                "month": month,
            }
        )
        if disabled_at is not UNSET:
            field_dict["disabled_at"] = disabled_at
        if metered_through is not UNSET:
            field_dict["metered_through"] = metered_through

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_cdn_zone_month import ZinnCdnZoneMonth  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = ZinnCdnZoneState(d.pop("state"))

        site_host = d.pop("site_host")

        origin_url = d.pop("origin_url")

        hostname = d.pop("hostname")

        connection_id = UUID(d.pop("connection_id"))

        enabled_at = datetime.datetime.fromisoformat(d.pop("enabled_at"))

        month = ZinnCdnZoneMonth.from_dict(d.pop("month"))

        def _parse_disabled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                disabled_at_type_0 = datetime.datetime.fromisoformat(data)

                return disabled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        disabled_at = _parse_disabled_at(d.pop("disabled_at", UNSET))

        def _parse_metered_through(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                metered_through_type_0 = datetime.date.fromisoformat(data)

                return metered_through_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        metered_through = _parse_metered_through(d.pop("metered_through", UNSET))

        zinn_cdn_zone = cls(
            id=id,
            state=state,
            site_host=site_host,
            origin_url=origin_url,
            hostname=hostname,
            connection_id=connection_id,
            enabled_at=enabled_at,
            month=month,
            disabled_at=disabled_at,
            metered_through=metered_through,
        )

        zinn_cdn_zone.additional_properties = d
        return zinn_cdn_zone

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
