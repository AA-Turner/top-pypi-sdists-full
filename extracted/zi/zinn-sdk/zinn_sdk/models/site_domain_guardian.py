from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_domain_guardian_expiry_state import SiteDomainGuardianExpiryState

T = TypeVar("T", bound="SiteDomainGuardian")


@_attrs_define
class SiteDomainGuardian:
    """
    Attributes:
        site_id (UUID):
        host (str):
        expiry_state (SiteDomainGuardianExpiryState):
        expires_on (datetime.date | None):
        days_left (int | None):
        registrar (str):
        pointing_state (str): The last pointing state seen, empty when never read.
        last_checked_at (datetime.datetime | None):
    """

    site_id: UUID
    host: str
    expiry_state: SiteDomainGuardianExpiryState
    expires_on: datetime.date | None
    days_left: int | None
    registrar: str
    pointing_state: str
    last_checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        host = self.host

        expiry_state = self.expiry_state.value

        expires_on: None | str
        if isinstance(self.expires_on, datetime.date):
            expires_on = self.expires_on.isoformat()
        else:
            expires_on = self.expires_on

        days_left: int | None
        days_left = self.days_left

        registrar = self.registrar

        pointing_state = self.pointing_state

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "host": host,
                "expiry_state": expiry_state,
                "expires_on": expires_on,
                "days_left": days_left,
                "registrar": registrar,
                "pointing_state": pointing_state,
                "last_checked_at": last_checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        host = d.pop("host")

        expiry_state = SiteDomainGuardianExpiryState(d.pop("expiry_state"))

        def _parse_expires_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_on_type_0 = datetime.date.fromisoformat(data)

                return expires_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        expires_on = _parse_expires_on(d.pop("expires_on"))

        def _parse_days_left(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        days_left = _parse_days_left(d.pop("days_left"))

        registrar = d.pop("registrar")

        pointing_state = d.pop("pointing_state")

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

        site_domain_guardian = cls(
            site_id=site_id,
            host=host,
            expiry_state=expiry_state,
            expires_on=expires_on,
            days_left=days_left,
            registrar=registrar,
            pointing_state=pointing_state,
            last_checked_at=last_checked_at,
        )

        site_domain_guardian.additional_properties = d
        return site_domain_guardian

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
