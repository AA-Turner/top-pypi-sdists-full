from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteMysqlDatabaseSlotStopped")


@_attrs_define
class SiteMysqlDatabaseSlotStopped:
    """
    Attributes:
        purchase_id (UUID):
        ends_on (datetime.date | None): The last day the slot works, or null when nothing was billing (a staff grant, or
            a slot already stopped).
    """

    purchase_id: UUID
    ends_on: datetime.date | None

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "purchase_id": purchase_id,
                "ends_on": ends_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        def _parse_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_on = _parse_ends_on(d.pop("ends_on"))

        site_mysql_database_slot_stopped = cls(
            purchase_id=purchase_id,
            ends_on=ends_on,
        )

        return site_mysql_database_slot_stopped
