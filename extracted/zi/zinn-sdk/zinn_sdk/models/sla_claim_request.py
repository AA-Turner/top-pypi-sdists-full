from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SlaClaimRequest")


@_attrs_define
class SlaClaimRequest:
    """
    Attributes:
        monitor_id (UUID):
        period_start (datetime.datetime): Any instant in the calendar month being claimed; the month is derived from it.
        credit_percent (int | None | Unset): The published tier claimed. Read **only** when the month is
            `unadjudicable`, and refused unless it is one of `SlaPolicy.tiers[].credit_percent` — a tier is never rounded to
            the nearest published one, because rounding would issue money at a rung nobody published.
    """

    monitor_id: UUID
    period_start: datetime.datetime
    credit_percent: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        monitor_id = str(self.monitor_id)

        period_start = self.period_start.isoformat()

        credit_percent: int | None | Unset
        if isinstance(self.credit_percent, Unset):
            credit_percent = UNSET
        else:
            credit_percent = self.credit_percent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "monitor_id": monitor_id,
                "period_start": period_start,
            }
        )
        if credit_percent is not UNSET:
            field_dict["credit_percent"] = credit_percent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        monitor_id = UUID(d.pop("monitor_id"))

        period_start = datetime.datetime.fromisoformat(d.pop("period_start"))

        def _parse_credit_percent(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        credit_percent = _parse_credit_percent(d.pop("credit_percent", UNSET))

        sla_claim_request = cls(
            monitor_id=monitor_id,
            period_start=period_start,
            credit_percent=credit_percent,
        )

        sla_claim_request.additional_properties = d
        return sla_claim_request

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
