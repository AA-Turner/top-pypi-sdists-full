from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.wholesale_rate_write_scope import WholesaleRateWriteScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="WholesaleRateWrite")


@_attrs_define
class WholesaleRateWrite:
    """
    Attributes:
        scope (WholesaleRateWriteScope):
        discount_bps (int):
        effective_from (datetime.date):
        program_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plan_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        effective_to (datetime.date | None | Unset):
        note (str | Unset):
    """

    scope: WholesaleRateWriteScope
    discount_bps: int
    effective_from: datetime.date
    program_id: UUID | Unset = UNSET
    product_line_id: UUID | Unset = UNSET
    plan_id: UUID | Unset = UNSET
    effective_to: datetime.date | None | Unset = UNSET
    note: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        scope = self.scope.value

        discount_bps = self.discount_bps

        effective_from = self.effective_from.isoformat()

        program_id: str | Unset = UNSET
        if not isinstance(self.program_id, Unset):
            program_id = str(self.program_id)

        product_line_id: str | Unset = UNSET
        if not isinstance(self.product_line_id, Unset):
            product_line_id = str(self.product_line_id)

        plan_id: str | Unset = UNSET
        if not isinstance(self.plan_id, Unset):
            plan_id = str(self.plan_id)

        effective_to: None | str | Unset
        if isinstance(self.effective_to, Unset):
            effective_to = UNSET
        elif isinstance(self.effective_to, datetime.date):
            effective_to = self.effective_to.isoformat()
        else:
            effective_to = self.effective_to

        note = self.note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "scope": scope,
                "discount_bps": discount_bps,
                "effective_from": effective_from,
            }
        )
        if program_id is not UNSET:
            field_dict["program_id"] = program_id
        if product_line_id is not UNSET:
            field_dict["product_line_id"] = product_line_id
        if plan_id is not UNSET:
            field_dict["plan_id"] = plan_id
        if effective_to is not UNSET:
            field_dict["effective_to"] = effective_to
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scope = WholesaleRateWriteScope(d.pop("scope"))

        discount_bps = d.pop("discount_bps")

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        _program_id = d.pop("program_id", UNSET)
        program_id: UUID | Unset
        if isinstance(_program_id, Unset):
            program_id = UNSET
        else:
            program_id = UUID(_program_id)

        _product_line_id = d.pop("product_line_id", UNSET)
        product_line_id: UUID | Unset
        if isinstance(_product_line_id, Unset):
            product_line_id = UNSET
        else:
            product_line_id = UUID(_product_line_id)

        _plan_id = d.pop("plan_id", UNSET)
        plan_id: UUID | Unset
        if isinstance(_plan_id, Unset):
            plan_id = UNSET
        else:
            plan_id = UUID(_plan_id)

        def _parse_effective_to(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_to_type_0 = datetime.date.fromisoformat(data)

                return effective_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        effective_to = _parse_effective_to(d.pop("effective_to", UNSET))

        note = d.pop("note", UNSET)

        wholesale_rate_write = cls(
            scope=scope,
            discount_bps=discount_bps,
            effective_from=effective_from,
            program_id=program_id,
            product_line_id=product_line_id,
            plan_id=plan_id,
            effective_to=effective_to,
            note=note,
        )

        return wholesale_rate_write
