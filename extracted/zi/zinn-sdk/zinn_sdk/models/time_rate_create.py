from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_rate_create_kind import TimeRateCreateKind
from ..models.time_rate_create_scope import TimeRateCreateScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeRateCreate")


@_attrs_define
class TimeRateCreate:
    """
    Attributes:
        scope (TimeRateCreateScope):
        amount_minor (int):
        currency (str):
        effective_from (datetime.date):
        scope_id (None | Unset | UUID):
        kind (TimeRateCreateKind | Unset):  Default: TimeRateCreateKind.HOURLY.
        org_id (UUID | Unset):
    """

    scope: TimeRateCreateScope
    amount_minor: int
    currency: str
    effective_from: datetime.date
    scope_id: None | Unset | UUID = UNSET
    kind: TimeRateCreateKind | Unset = TimeRateCreateKind.HOURLY
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        scope = self.scope.value

        amount_minor = self.amount_minor

        currency = self.currency

        effective_from = self.effective_from.isoformat()

        scope_id: None | str | Unset
        if isinstance(self.scope_id, Unset):
            scope_id = UNSET
        elif isinstance(self.scope_id, UUID):
            scope_id = str(self.scope_id)
        else:
            scope_id = self.scope_id

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "scope": scope,
                "amount_minor": amount_minor,
                "currency": currency,
                "effective_from": effective_from,
            }
        )
        if scope_id is not UNSET:
            field_dict["scope_id"] = scope_id
        if kind is not UNSET:
            field_dict["kind"] = kind
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scope = TimeRateCreateScope(d.pop("scope"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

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

        _kind = d.pop("kind", UNSET)
        kind: TimeRateCreateKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = TimeRateCreateKind(_kind)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        time_rate_create = cls(
            scope=scope,
            amount_minor=amount_minor,
            currency=currency,
            effective_from=effective_from,
            scope_id=scope_id,
            kind=kind,
            org_id=org_id,
        )

        return time_rate_create
