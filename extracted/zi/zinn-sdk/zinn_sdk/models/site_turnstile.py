from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_turnstile_key_source import SiteTurnstileKeySource
from ..models.site_turnstile_status import SiteTurnstileStatus
from ..models.site_turnstile_step import SiteTurnstileStep
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_turnstile_read_back import SiteTurnstileReadBack


T = TypeVar("T", bound="SiteTurnstile")


@_attrs_define
class SiteTurnstile:
    """
    Attributes:
        status (SiteTurnstileStatus):
        sitekey (str): PUBLIC (it is in the page HTML).
        cf_account_id (str):
        places (list[str]):
        last_error (str):
        verified_at (datetime.datetime | None | Unset):
        updated_at (datetime.datetime | Unset):
        changed_by (str | Unset):
        requested_at (datetime.datetime | None | Unset):
        available (bool | Unset):
        enabled (bool | Unset): What was last asked for.
        step (SiteTurnstileStep | Unset):
        busy (bool | Unset):
        stale (bool | Unset):
        key_source (SiteTurnstileKeySource | Unset): `own`: the customer's own Turnstile widget keys (1105#26);
            `sitekey` is theirs and `cf_account_id` empty.
        rotated_at (datetime.datetime | None | Unset): When the platform widget's secret was last rotated.
        read_back (SiteTurnstileReadBack | Unset): `check` only: what the site answered.
    """

    status: SiteTurnstileStatus
    sitekey: str
    cf_account_id: str
    places: list[str]
    last_error: str
    verified_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    changed_by: str | Unset = UNSET
    requested_at: datetime.datetime | None | Unset = UNSET
    available: bool | Unset = UNSET
    enabled: bool | Unset = UNSET
    step: SiteTurnstileStep | Unset = UNSET
    busy: bool | Unset = UNSET
    stale: bool | Unset = UNSET
    key_source: SiteTurnstileKeySource | Unset = UNSET
    rotated_at: datetime.datetime | None | Unset = UNSET
    read_back: SiteTurnstileReadBack | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        sitekey = self.sitekey

        cf_account_id = self.cf_account_id

        places = self.places

        last_error = self.last_error

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        changed_by = self.changed_by

        requested_at: None | str | Unset
        if isinstance(self.requested_at, Unset):
            requested_at = UNSET
        elif isinstance(self.requested_at, datetime.datetime):
            requested_at = self.requested_at.isoformat()
        else:
            requested_at = self.requested_at

        available = self.available

        enabled = self.enabled

        step: str | Unset = UNSET
        if not isinstance(self.step, Unset):
            step = self.step.value

        busy = self.busy

        stale = self.stale

        key_source: str | Unset = UNSET
        if not isinstance(self.key_source, Unset):
            key_source = self.key_source.value

        rotated_at: None | str | Unset
        if isinstance(self.rotated_at, Unset):
            rotated_at = UNSET
        elif isinstance(self.rotated_at, datetime.datetime):
            rotated_at = self.rotated_at.isoformat()
        else:
            rotated_at = self.rotated_at

        read_back: dict[str, Any] | Unset = UNSET
        if not isinstance(self.read_back, Unset):
            read_back = self.read_back.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "sitekey": sitekey,
                "cf_account_id": cf_account_id,
                "places": places,
                "last_error": last_error,
            }
        )
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if changed_by is not UNSET:
            field_dict["changed_by"] = changed_by
        if requested_at is not UNSET:
            field_dict["requested_at"] = requested_at
        if available is not UNSET:
            field_dict["available"] = available
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if step is not UNSET:
            field_dict["step"] = step
        if busy is not UNSET:
            field_dict["busy"] = busy
        if stale is not UNSET:
            field_dict["stale"] = stale
        if key_source is not UNSET:
            field_dict["key_source"] = key_source
        if rotated_at is not UNSET:
            field_dict["rotated_at"] = rotated_at
        if read_back is not UNSET:
            field_dict["read_back"] = read_back

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_turnstile_read_back import SiteTurnstileReadBack  # noqa: PLC0415

        d = dict(src_dict)
        status = SiteTurnstileStatus(d.pop("status"))

        sitekey = d.pop("sitekey")

        cf_account_id = d.pop("cf_account_id")

        places = cast(list[str], d.pop("places"))

        last_error = d.pop("last_error")

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        changed_by = d.pop("changed_by", UNSET)

        def _parse_requested_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        requested_at = _parse_requested_at(d.pop("requested_at", UNSET))

        available = d.pop("available", UNSET)

        enabled = d.pop("enabled", UNSET)

        _step = d.pop("step", UNSET)
        step: SiteTurnstileStep | Unset
        if isinstance(_step, Unset):
            step = UNSET
        else:
            step = SiteTurnstileStep(_step)

        busy = d.pop("busy", UNSET)

        stale = d.pop("stale", UNSET)

        _key_source = d.pop("key_source", UNSET)
        key_source: SiteTurnstileKeySource | Unset
        if isinstance(_key_source, Unset):
            key_source = UNSET
        else:
            key_source = SiteTurnstileKeySource(_key_source)

        def _parse_rotated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rotated_at_type_0 = datetime.datetime.fromisoformat(data)

                return rotated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        rotated_at = _parse_rotated_at(d.pop("rotated_at", UNSET))

        _read_back = d.pop("read_back", UNSET)
        read_back: SiteTurnstileReadBack | Unset
        if isinstance(_read_back, Unset):
            read_back = UNSET
        else:
            read_back = SiteTurnstileReadBack.from_dict(_read_back)

        site_turnstile = cls(
            status=status,
            sitekey=sitekey,
            cf_account_id=cf_account_id,
            places=places,
            last_error=last_error,
            verified_at=verified_at,
            updated_at=updated_at,
            changed_by=changed_by,
            requested_at=requested_at,
            available=available,
            enabled=enabled,
            step=step,
            busy=busy,
            stale=stale,
            key_source=key_source,
            rotated_at=rotated_at,
            read_back=read_back,
        )

        site_turnstile.additional_properties = d
        return site_turnstile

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
