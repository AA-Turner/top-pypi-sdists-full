from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_rate_kind import TimeRateKind
from ..models.time_rate_scope import TimeRateScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeRate")


@_attrs_define
class TimeRate:
    """
    Attributes:
        id (UUID):
        scope (TimeRateScope):
        kind (TimeRateKind):
        amount_minor (int): Minor units. For `hourly`, the price of ONE HOUR — ⛔ never a price per minute, and never
            divided by 60 anywhere on this API.
        currency (str):
        effective_from (datetime.date): Applies to work done on or after this date. Resolution is against the **work's**
            date, never today, so a rate rise does not re-price last month.
        archived (bool):
        scope_id (None | Unset | UUID): The task/project/client this applies to. `null` exactly when scope is `org`.
    """

    id: UUID
    scope: TimeRateScope
    kind: TimeRateKind
    amount_minor: int
    currency: str
    effective_from: datetime.date
    archived: bool
    scope_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        scope = self.scope.value

        kind = self.kind.value

        amount_minor = self.amount_minor

        currency = self.currency

        effective_from = self.effective_from.isoformat()

        archived = self.archived

        scope_id: None | str | Unset
        if isinstance(self.scope_id, Unset):
            scope_id = UNSET
        elif isinstance(self.scope_id, UUID):
            scope_id = str(self.scope_id)
        else:
            scope_id = self.scope_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "scope": scope,
                "kind": kind,
                "amount_minor": amount_minor,
                "currency": currency,
                "effective_from": effective_from,
                "archived": archived,
            }
        )
        if scope_id is not UNSET:
            field_dict["scope_id"] = scope_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        scope = TimeRateScope(d.pop("scope"))

        kind = TimeRateKind(d.pop("kind"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        archived = d.pop("archived")

        def _parse_scope_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_id_type_0 = UUID(data)

                return scope_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        scope_id = _parse_scope_id(d.pop("scope_id", UNSET))

        time_rate = cls(
            id=id,
            scope=scope,
            kind=kind,
            amount_minor=amount_minor,
            currency=currency,
            effective_from=effective_from,
            archived=archived,
            scope_id=scope_id,
        )

        return time_rate
