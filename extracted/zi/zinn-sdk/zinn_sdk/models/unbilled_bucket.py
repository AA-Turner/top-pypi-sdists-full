from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="UnbilledBucket")


@_attrs_define
class UnbilledBucket:
    """
    Attributes:
        client_id (None | UUID):
        currency (str):
        value_minor (int): Hourly work, in minor units.
        total_minor (int):
        minutes (int):
        billable (bool):
        fixed_value_minor (int | Unset): Fixed-price work not yet billed.
        duration_label (str | Unset):
        entry_count (int | Unset):
        unpriced_minutes (int | Unset): ⛔ Minutes logged against work with **no rate card**, reported separately from
            the money. They are not worth zero, they are unpriced — an agency that cannot see them will not fix them, and a
            threshold schedule would sit under its trigger for ever.
        unpriced_entry_count (int | Unset):
        fixed_task_count (int | Unset):
        blocked_reason (str | Unset): Why this client cannot be billed — set when a rate card's currency disagrees with
            the project's. Names both currencies so the screen can say what to fix.
    """

    client_id: None | UUID
    currency: str
    value_minor: int
    total_minor: int
    minutes: int
    billable: bool
    fixed_value_minor: int | Unset = UNSET
    duration_label: str | Unset = UNSET
    entry_count: int | Unset = UNSET
    unpriced_minutes: int | Unset = UNSET
    unpriced_entry_count: int | Unset = UNSET
    fixed_task_count: int | Unset = UNSET
    blocked_reason: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        client_id: None | str
        if isinstance(self.client_id, UUID):
            client_id = str(self.client_id)
        else:
            client_id = self.client_id

        currency = self.currency

        value_minor = self.value_minor

        total_minor = self.total_minor

        minutes = self.minutes

        billable = self.billable

        fixed_value_minor = self.fixed_value_minor

        duration_label = self.duration_label

        entry_count = self.entry_count

        unpriced_minutes = self.unpriced_minutes

        unpriced_entry_count = self.unpriced_entry_count

        fixed_task_count = self.fixed_task_count

        blocked_reason = self.blocked_reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "client_id": client_id,
                "currency": currency,
                "value_minor": value_minor,
                "total_minor": total_minor,
                "minutes": minutes,
                "billable": billable,
            }
        )
        if fixed_value_minor is not UNSET:
            field_dict["fixed_value_minor"] = fixed_value_minor
        if duration_label is not UNSET:
            field_dict["duration_label"] = duration_label
        if entry_count is not UNSET:
            field_dict["entry_count"] = entry_count
        if unpriced_minutes is not UNSET:
            field_dict["unpriced_minutes"] = unpriced_minutes
        if unpriced_entry_count is not UNSET:
            field_dict["unpriced_entry_count"] = unpriced_entry_count
        if fixed_task_count is not UNSET:
            field_dict["fixed_task_count"] = fixed_task_count
        if blocked_reason is not UNSET:
            field_dict["blocked_reason"] = blocked_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_client_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_id_type_0 = UUID(data)

                return client_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        client_id = _parse_client_id(d.pop("client_id"))

        currency = d.pop("currency")

        value_minor = d.pop("value_minor")

        total_minor = d.pop("total_minor")

        minutes = d.pop("minutes")

        billable = d.pop("billable")

        fixed_value_minor = d.pop("fixed_value_minor", UNSET)

        duration_label = d.pop("duration_label", UNSET)

        entry_count = d.pop("entry_count", UNSET)

        unpriced_minutes = d.pop("unpriced_minutes", UNSET)

        unpriced_entry_count = d.pop("unpriced_entry_count", UNSET)

        fixed_task_count = d.pop("fixed_task_count", UNSET)

        blocked_reason = d.pop("blocked_reason", UNSET)

        unbilled_bucket = cls(
            client_id=client_id,
            currency=currency,
            value_minor=value_minor,
            total_minor=total_minor,
            minutes=minutes,
            billable=billable,
            fixed_value_minor=fixed_value_minor,
            duration_label=duration_label,
            entry_count=entry_count,
            unpriced_minutes=unpriced_minutes,
            unpriced_entry_count=unpriced_entry_count,
            fixed_task_count=fixed_task_count,
            blocked_reason=blocked_reason,
        )

        return unbilled_bucket
