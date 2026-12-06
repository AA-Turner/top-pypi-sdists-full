from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_server_lite_speed_trial_notice import ComputeServerLiteSpeedTrialNotice


T = TypeVar("T", bound="ComputeServerLiteSpeedTrial")


@_attrs_define
class ComputeServerLiteSpeedTrial:
    """CP-LSWS r14. The LiteSpeed Enterprise free-trial card of one server.

    Attributes:
        available (bool): True when a trial may start now.
        refusal (None | str): The `refusal.compute.lswsTrial*` key when it may not; null otherwise.
        days (int): The trial length in days (15).
        notice (ComputeServerLiteSpeedTrialNotice):
        active (bool): True while a trial is running on this server.
        trial_ends_at (datetime.datetime | None): When the running trial ends; null when none is running.
    """

    available: bool
    refusal: None | str
    days: int
    notice: ComputeServerLiteSpeedTrialNotice
    active: bool
    trial_ends_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        refusal: None | str
        refusal = self.refusal

        days = self.days

        notice = self.notice.to_dict()

        active = self.active

        trial_ends_at: None | str
        if isinstance(self.trial_ends_at, datetime.datetime):
            trial_ends_at = self.trial_ends_at.isoformat()
        else:
            trial_ends_at = self.trial_ends_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "available": available,
                "refusal": refusal,
                "days": days,
                "notice": notice,
                "active": active,
                "trial_ends_at": trial_ends_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_lite_speed_trial_notice import ComputeServerLiteSpeedTrialNotice  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        days = d.pop("days")

        notice = ComputeServerLiteSpeedTrialNotice.from_dict(d.pop("notice"))

        active = d.pop("active")

        def _parse_trial_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return trial_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        trial_ends_at = _parse_trial_ends_at(d.pop("trial_ends_at"))

        compute_server_lite_speed_trial = cls(
            available=available,
            refusal=refusal,
            days=days,
            notice=notice,
            active=active,
            trial_ends_at=trial_ends_at,
        )

        return compute_server_lite_speed_trial
