from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_signin_mails_stop import ContainerSigninMailsStop
from ..models.container_signin_mode import ContainerSigninMode
from ..models.container_signin_reason import ContainerSigninReason

T = TypeVar("T", bound="ContainerSignin")


@_attrs_define
class ContainerSignin:
    """
    Attributes:
        available (bool):
        reason (ContainerSigninReason):
        enabled (bool):
        mode (ContainerSigninMode):
        stopped (bool): We stopped it after reports of unwanted email.
        contact (str):
        sign_in_url (str):
        mails_today (int):
        mails_today_limit (int):
        mails_month (int):
        mails_month_limit (int):
        mails_full (bool):
        mails_stop (ContainerSigninMailsStop): Why no sign-in or booking email of the app goes out right now; empty
            while they go out.
        mails_resume_at (datetime.datetime | None): When the emails start again by themselves.
        people (int):
        people_limit (int):
    """

    available: bool
    reason: ContainerSigninReason
    enabled: bool
    mode: ContainerSigninMode
    stopped: bool
    contact: str
    sign_in_url: str
    mails_today: int
    mails_today_limit: int
    mails_month: int
    mails_month_limit: int
    mails_full: bool
    mails_stop: ContainerSigninMailsStop
    mails_resume_at: datetime.datetime | None
    people: int
    people_limit: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        enabled = self.enabled

        mode = self.mode.value

        stopped = self.stopped

        contact = self.contact

        sign_in_url = self.sign_in_url

        mails_today = self.mails_today

        mails_today_limit = self.mails_today_limit

        mails_month = self.mails_month

        mails_month_limit = self.mails_month_limit

        mails_full = self.mails_full

        mails_stop = self.mails_stop.value

        mails_resume_at: None | str
        if isinstance(self.mails_resume_at, datetime.datetime):
            mails_resume_at = self.mails_resume_at.isoformat()
        else:
            mails_resume_at = self.mails_resume_at

        people = self.people

        people_limit = self.people_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "enabled": enabled,
                "mode": mode,
                "stopped": stopped,
                "contact": contact,
                "sign_in_url": sign_in_url,
                "mails_today": mails_today,
                "mails_today_limit": mails_today_limit,
                "mails_month": mails_month,
                "mails_month_limit": mails_month_limit,
                "mails_full": mails_full,
                "mails_stop": mails_stop,
                "mails_resume_at": mails_resume_at,
                "people": people,
                "people_limit": people_limit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        reason = ContainerSigninReason(d.pop("reason"))

        enabled = d.pop("enabled")

        mode = ContainerSigninMode(d.pop("mode"))

        stopped = d.pop("stopped")

        contact = d.pop("contact")

        sign_in_url = d.pop("sign_in_url")

        mails_today = d.pop("mails_today")

        mails_today_limit = d.pop("mails_today_limit")

        mails_month = d.pop("mails_month")

        mails_month_limit = d.pop("mails_month_limit")

        mails_full = d.pop("mails_full")

        mails_stop = ContainerSigninMailsStop(d.pop("mails_stop"))

        def _parse_mails_resume_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mails_resume_at_type_0 = datetime.datetime.fromisoformat(data)

                return mails_resume_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        mails_resume_at = _parse_mails_resume_at(d.pop("mails_resume_at"))

        people = d.pop("people")

        people_limit = d.pop("people_limit")

        container_signin = cls(
            available=available,
            reason=reason,
            enabled=enabled,
            mode=mode,
            stopped=stopped,
            contact=contact,
            sign_in_url=sign_in_url,
            mails_today=mails_today,
            mails_today_limit=mails_today_limit,
            mails_month=mails_month,
            mails_month_limit=mails_month_limit,
            mails_full=mails_full,
            mails_stop=mails_stop,
            mails_resume_at=mails_resume_at,
            people=people,
            people_limit=people_limit,
        )

        container_signin.additional_properties = d
        return container_signin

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
