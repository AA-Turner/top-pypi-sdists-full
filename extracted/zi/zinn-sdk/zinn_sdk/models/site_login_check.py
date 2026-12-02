from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_login_check_error_code import SiteLoginCheckErrorCode
from ..models.site_login_check_key_source import SiteLoginCheckKeySource
from ..models.site_login_check_places_item import SiteLoginCheckPlacesItem
from ..models.site_login_check_status import SiteLoginCheckStatus
from ..models.site_login_check_step import SiteLoginCheckStep

T = TypeVar("T", bound="SiteLoginCheck")


@_attrs_define
class SiteLoginCheck:
    """
    Attributes:
        key_source (SiteLoginCheckKeySource): `platform`: a widget we create. `own`: the customer's own keys (PUT
            /keys).
        sitekey (None | str): The PUBLIC sitekey the site uses now. Never the secret.
        own_sitekey (None | str): The customer's own PUBLIC sitekey, when set. The secret is never returned.
        places (list[SiteLoginCheckPlacesItem]): The forms the check protects.
        all_places (list[str]): Every form the check can protect (the picker's choices).
        can_rotate (bool): `true` for a platform widget that exists (POST /rotate).
        rotated_at (datetime.datetime | None):
        available (bool):
        enabled (bool): What was last asked for.
        status (SiteLoginCheckStatus):
        step (SiteLoginCheckStep):
        busy (bool):
        stale (bool):
        error_code (SiteLoginCheckErrorCode):
        verified_at (datetime.datetime | None):
        requested_at (datetime.datetime | None):
    """

    key_source: SiteLoginCheckKeySource
    sitekey: None | str
    own_sitekey: None | str
    places: list[SiteLoginCheckPlacesItem]
    all_places: list[str]
    can_rotate: bool
    rotated_at: datetime.datetime | None
    available: bool
    enabled: bool
    status: SiteLoginCheckStatus
    step: SiteLoginCheckStep
    busy: bool
    stale: bool
    error_code: SiteLoginCheckErrorCode
    verified_at: datetime.datetime | None
    requested_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key_source = self.key_source.value

        sitekey: None | str
        sitekey = self.sitekey

        own_sitekey: None | str
        own_sitekey = self.own_sitekey

        places = []
        for places_item_data in self.places:
            places_item = places_item_data.value
            places.append(places_item)

        all_places = self.all_places

        can_rotate = self.can_rotate

        rotated_at: None | str
        if isinstance(self.rotated_at, datetime.datetime):
            rotated_at = self.rotated_at.isoformat()
        else:
            rotated_at = self.rotated_at

        available = self.available

        enabled = self.enabled

        status = self.status.value

        step = self.step.value

        busy = self.busy

        stale = self.stale

        error_code = self.error_code.value

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        requested_at: None | str
        if isinstance(self.requested_at, datetime.datetime):
            requested_at = self.requested_at.isoformat()
        else:
            requested_at = self.requested_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key_source": key_source,
                "sitekey": sitekey,
                "own_sitekey": own_sitekey,
                "places": places,
                "all_places": all_places,
                "can_rotate": can_rotate,
                "rotated_at": rotated_at,
                "available": available,
                "enabled": enabled,
                "status": status,
                "step": step,
                "busy": busy,
                "stale": stale,
                "error_code": error_code,
                "verified_at": verified_at,
                "requested_at": requested_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key_source = SiteLoginCheckKeySource(d.pop("key_source"))

        def _parse_sitekey(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        sitekey = _parse_sitekey(d.pop("sitekey"))

        def _parse_own_sitekey(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        own_sitekey = _parse_own_sitekey(d.pop("own_sitekey"))

        places = []
        _places = d.pop("places")
        for places_item_data in _places:
            places_item = SiteLoginCheckPlacesItem(places_item_data)

            places.append(places_item)

        all_places = cast(list[str], d.pop("all_places"))

        can_rotate = d.pop("can_rotate")

        def _parse_rotated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rotated_at_type_0 = datetime.datetime.fromisoformat(data)

                return rotated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        rotated_at = _parse_rotated_at(d.pop("rotated_at"))

        available = d.pop("available")

        enabled = d.pop("enabled")

        status = SiteLoginCheckStatus(d.pop("status"))

        step = SiteLoginCheckStep(d.pop("step"))

        busy = d.pop("busy")

        stale = d.pop("stale")

        error_code = SiteLoginCheckErrorCode(d.pop("error_code"))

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

        def _parse_requested_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        requested_at = _parse_requested_at(d.pop("requested_at"))

        site_login_check = cls(
            key_source=key_source,
            sitekey=sitekey,
            own_sitekey=own_sitekey,
            places=places,
            all_places=all_places,
            can_rotate=can_rotate,
            rotated_at=rotated_at,
            available=available,
            enabled=enabled,
            status=status,
            step=step,
            busy=busy,
            stale=stale,
            error_code=error_code,
            verified_at=verified_at,
            requested_at=requested_at,
        )

        site_login_check.additional_properties = d
        return site_login_check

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
