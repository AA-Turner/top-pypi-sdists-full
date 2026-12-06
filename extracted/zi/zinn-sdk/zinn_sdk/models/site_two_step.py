from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_two_step_error_code import SiteTwoStepErrorCode
from ..models.site_two_step_status import SiteTwoStepStatus
from ..models.site_two_step_step import SiteTwoStepStep

T = TypeVar("T", bound="SiteTwoStep")


@_attrs_define
class SiteTwoStep:
    """Two-step sign-in on one WordPress site (BUILD-PANEL r197).

    Attributes:
        available (bool):
        enabled (bool):
        admins_required (bool):
        status (SiteTwoStepStatus):
        step (SiteTwoStepStep):
        busy (bool):
        stale (bool):
        error_code (SiteTwoStepErrorCode):
        enrolled_users (int | None):
        verified_at (datetime.datetime | None):
        requested_at (datetime.datetime | None):
    """

    available: bool
    enabled: bool
    admins_required: bool
    status: SiteTwoStepStatus
    step: SiteTwoStepStep
    busy: bool
    stale: bool
    error_code: SiteTwoStepErrorCode
    enrolled_users: int | None
    verified_at: datetime.datetime | None
    requested_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        enabled = self.enabled

        admins_required = self.admins_required

        status = self.status.value

        step = self.step.value

        busy = self.busy

        stale = self.stale

        error_code = self.error_code.value

        enrolled_users: int | None
        enrolled_users = self.enrolled_users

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
                "available": available,
                "enabled": enabled,
                "admins_required": admins_required,
                "status": status,
                "step": step,
                "busy": busy,
                "stale": stale,
                "error_code": error_code,
                "enrolled_users": enrolled_users,
                "verified_at": verified_at,
                "requested_at": requested_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        enabled = d.pop("enabled")

        admins_required = d.pop("admins_required")

        status = SiteTwoStepStatus(d.pop("status"))

        step = SiteTwoStepStep(d.pop("step"))

        busy = d.pop("busy")

        stale = d.pop("stale")

        error_code = SiteTwoStepErrorCode(d.pop("error_code"))

        def _parse_enrolled_users(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        enrolled_users = _parse_enrolled_users(d.pop("enrolled_users"))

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

        site_two_step = cls(
            available=available,
            enabled=enabled,
            admins_required=admins_required,
            status=status,
            step=step,
            busy=busy,
            stale=stale,
            error_code=error_code,
            enrolled_users=enrolled_users,
            verified_at=verified_at,
            requested_at=requested_at,
        )

        site_two_step.additional_properties = d
        return site_two_step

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
