from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceApprovalSummary")


@_attrs_define
class MarketplaceApprovalSummary:
    """Counted over the WHOLE queue, never over the page — a "3 breaching" that meant "3 on this page" would read as fixed
    the moment somebody paged forward.

        Attributes:
            pending (int):
            oldest_age_hours (float):
            sla_hours (int): Served so the console and the Prometheus rule read one number. Two copies is how a dashboard
                comes to say "fine" while an alert is firing.
            breaching (int):
            oldest_pending_at (datetime.datetime | None | Unset):
    """

    pending: int
    oldest_age_hours: float
    sla_hours: int
    breaching: int
    oldest_pending_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pending = self.pending

        oldest_age_hours = self.oldest_age_hours

        sla_hours = self.sla_hours

        breaching = self.breaching

        oldest_pending_at: None | str | Unset
        if isinstance(self.oldest_pending_at, Unset):
            oldest_pending_at = UNSET
        elif isinstance(self.oldest_pending_at, datetime.datetime):
            oldest_pending_at = self.oldest_pending_at.isoformat()
        else:
            oldest_pending_at = self.oldest_pending_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pending": pending,
                "oldest_age_hours": oldest_age_hours,
                "sla_hours": sla_hours,
                "breaching": breaching,
            }
        )
        if oldest_pending_at is not UNSET:
            field_dict["oldest_pending_at"] = oldest_pending_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pending = d.pop("pending")

        oldest_age_hours = d.pop("oldest_age_hours")

        sla_hours = d.pop("sla_hours")

        breaching = d.pop("breaching")

        def _parse_oldest_pending_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                oldest_pending_at_type_0 = datetime.datetime.fromisoformat(data)

                return oldest_pending_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        oldest_pending_at = _parse_oldest_pending_at(d.pop("oldest_pending_at", UNSET))

        marketplace_approval_summary = cls(
            pending=pending,
            oldest_age_hours=oldest_age_hours,
            sla_hours=sla_hours,
            breaching=breaching,
            oldest_pending_at=oldest_pending_at,
        )

        marketplace_approval_summary.additional_properties = d
        return marketplace_approval_summary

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
