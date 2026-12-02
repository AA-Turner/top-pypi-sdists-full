from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_watched_account_recent_item_trigger import AdminWatchedAccountRecentItemTrigger
from ..models.admin_watched_account_recent_item_verdict import AdminWatchedAccountRecentItemVerdict
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminWatchedAccountRecentItem")


@_attrs_define
class AdminWatchedAccountRecentItem:
    """
    Attributes:
        site_id (UUID):
        verdict (AdminWatchedAccountRecentItemVerdict):
        trigger (AdminWatchedAccountRecentItemTrigger):
        at (datetime.datetime | None | Unset):
    """

    site_id: UUID
    verdict: AdminWatchedAccountRecentItemVerdict
    trigger: AdminWatchedAccountRecentItemTrigger
    at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        verdict = self.verdict.value

        trigger = self.trigger.value

        at: None | str | Unset
        if isinstance(self.at, Unset):
            at = UNSET
        elif isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "verdict": verdict,
                "trigger": trigger,
            }
        )
        if at is not UNSET:
            field_dict["at"] = at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        verdict = AdminWatchedAccountRecentItemVerdict(d.pop("verdict"))

        trigger = AdminWatchedAccountRecentItemTrigger(d.pop("trigger"))

        def _parse_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        at = _parse_at(d.pop("at", UNSET))

        admin_watched_account_recent_item = cls(
            site_id=site_id,
            verdict=verdict,
            trigger=trigger,
            at=at,
        )

        admin_watched_account_recent_item.additional_properties = d
        return admin_watched_account_recent_item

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
