from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="BoostCancelResult")


@_attrs_define
class BoostCancelResult:
    """
    Attributes:
        purchase_id (UUID):
        extra_code (str):
        ends_at (datetime.date | None): The last day the boost works (the end of the paid month); after it the site
            drops back to its plan's limits at the next converge.
    """

    purchase_id: UUID
    extra_code: str
    ends_at: datetime.date | None

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        extra_code = self.extra_code

        ends_at: None | str
        if isinstance(self.ends_at, datetime.date):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "purchase_id": purchase_id,
                "extra_code": extra_code,
                "ends_at": ends_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        extra_code = d.pop("extra_code")

        def _parse_ends_at(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.date.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        boost_cancel_result = cls(
            purchase_id=purchase_id,
            extra_code=extra_code,
            ends_at=ends_at,
        )

        return boost_cancel_result
