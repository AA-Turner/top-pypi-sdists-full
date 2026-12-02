from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAutopilotAccountHoldType0")


@_attrs_define
class AdsAutopilotAccountHoldType0:
    """za-80 (docs/1006 §53): whether Google has paused the whole account (advertiser verification, suspension, billing),
    read every hour. While `held`, no automatic change judged on traffic is sent or queued; the hour it lifts the
    autopilot resumes and every running push test's end date moves on by the days it was paused (`tests_extended`). Null
    before the account was first checked. Read from rows only.

        Attributes:
            held (bool):
            reason (str): Google's signal, in English (e.g. `customer.status SUSPENDED`); empty when never held.
            since (datetime.datetime | None): When serving stopped (the current or the last hold).
            lifted_at (datetime.datetime | None): When the last hold lifted; null while held or never held.
            last_checked (datetime.datetime | None):
            tests_extended (list[str]): The push tests whose end date the last lift moved on.
    """

    held: bool
    reason: str
    since: datetime.datetime | None
    lifted_at: datetime.datetime | None
    last_checked: datetime.datetime | None
    tests_extended: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        held = self.held

        reason = self.reason

        since: None | str
        if isinstance(self.since, datetime.datetime):
            since = self.since.isoformat()
        else:
            since = self.since

        lifted_at: None | str
        if isinstance(self.lifted_at, datetime.datetime):
            lifted_at = self.lifted_at.isoformat()
        else:
            lifted_at = self.lifted_at

        last_checked: None | str
        if isinstance(self.last_checked, datetime.datetime):
            last_checked = self.last_checked.isoformat()
        else:
            last_checked = self.last_checked

        tests_extended = self.tests_extended

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "held": held,
                "reason": reason,
                "since": since,
                "lifted_at": lifted_at,
                "last_checked": last_checked,
                "tests_extended": tests_extended,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        held = d.pop("held")

        reason = d.pop("reason")

        def _parse_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                since_type_0 = datetime.datetime.fromisoformat(data)

                return since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        since = _parse_since(d.pop("since"))

        def _parse_lifted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                lifted_at_type_0 = datetime.datetime.fromisoformat(data)

                return lifted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        lifted_at = _parse_lifted_at(d.pop("lifted_at"))

        def _parse_last_checked(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked = _parse_last_checked(d.pop("last_checked"))

        tests_extended = cast(list[str], d.pop("tests_extended"))

        ads_autopilot_account_hold_type_0 = cls(
            held=held,
            reason=reason,
            since=since,
            lifted_at=lifted_at,
            last_checked=last_checked,
            tests_extended=tests_extended,
        )

        ads_autopilot_account_hold_type_0.additional_properties = d
        return ads_autopilot_account_hold_type_0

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
