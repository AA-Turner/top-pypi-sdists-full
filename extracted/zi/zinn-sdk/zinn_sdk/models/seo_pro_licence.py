from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoProLicence")


@_attrs_define
class SeoProLicence:
    """
    Attributes:
        verified (bool): The allowance is in force now.
        reason (str): Empty, or why the posted licence was refused.
        plan (str): personal, business, agency, or empty.
        trial (bool):
        verified_at (datetime.datetime | None):
        weekly_allowance (int):
        used (int):
        remaining (int):
        week_start (datetime.datetime):
    """

    verified: bool
    reason: str
    plan: str
    trial: bool
    verified_at: datetime.datetime | None
    weekly_allowance: int
    used: int
    remaining: int
    week_start: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verified = self.verified

        reason = self.reason

        plan = self.plan

        trial = self.trial

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        weekly_allowance = self.weekly_allowance

        used = self.used

        remaining = self.remaining

        week_start = self.week_start.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verified": verified,
                "reason": reason,
                "plan": plan,
                "trial": trial,
                "verified_at": verified_at,
                "weekly_allowance": weekly_allowance,
                "used": used,
                "remaining": remaining,
                "week_start": week_start,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        verified = d.pop("verified")

        reason = d.pop("reason")

        plan = d.pop("plan")

        trial = d.pop("trial")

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

        weekly_allowance = d.pop("weekly_allowance")

        used = d.pop("used")

        remaining = d.pop("remaining")

        week_start = datetime.datetime.fromisoformat(d.pop("week_start"))

        seo_pro_licence = cls(
            verified=verified,
            reason=reason,
            plan=plan,
            trial=trial,
            verified_at=verified_at,
            weekly_allowance=weekly_allowance,
            used=used,
            remaining=remaining,
            week_start=week_start,
        )

        seo_pro_licence.additional_properties = d
        return seo_pro_licence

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
