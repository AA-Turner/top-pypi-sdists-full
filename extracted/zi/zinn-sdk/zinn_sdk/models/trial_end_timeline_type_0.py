from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TrialEndTimelineType0")


@_attrs_define
class TrialEndTimelineType0:
    """P1-071. What happens to the trial's sites after it ends, read from the rules that apply it (the template's grace
    days and the live keep window): the day they stop serving and the earliest day they and all their backups are
    deleted. `null` for a trial that is converted, cancelled or switched.

        Attributes:
            offline_at (datetime.datetime):
            delete_at (datetime.datetime | None): `null` when nothing will be deleted (the org has paid or subscribed, is
                one of ours, or the unpaid-trial purge is switched off).
    """

    offline_at: datetime.datetime
    delete_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offline_at = self.offline_at.isoformat()

        delete_at: None | str
        if isinstance(self.delete_at, datetime.datetime):
            delete_at = self.delete_at.isoformat()
        else:
            delete_at = self.delete_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offline_at": offline_at,
                "delete_at": delete_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        offline_at = datetime.datetime.fromisoformat(d.pop("offline_at"))

        def _parse_delete_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delete_at_type_0 = datetime.datetime.fromisoformat(data)

                return delete_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        delete_at = _parse_delete_at(d.pop("delete_at"))

        trial_end_timeline_type_0 = cls(
            offline_at=offline_at,
            delete_at=delete_at,
        )

        trial_end_timeline_type_0.additional_properties = d
        return trial_end_timeline_type_0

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
