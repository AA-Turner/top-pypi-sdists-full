from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteLveStateUpgradeHeldType1")


@_attrs_define
class SiteLveStateUpgradeHeldType1:
    """
    Attributes:
        purchase_id (UUID):
        level (int):
        extra_code (str):
        renews_on (datetime.date | None): The next renewal, or `null` when nothing renews ($0 boost, or removal already
            scheduled).
        renews (bool): `true` exactly when `renews_on` is set.
        ends_on (datetime.date | None): The last day a paid boost works once its removal is scheduled; `null` while it
            renews and for a $0 boost, which has no end.
    """

    purchase_id: UUID
    level: int
    extra_code: str
    renews_on: datetime.date | None
    renews: bool
    ends_on: datetime.date | None

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        level = self.level

        extra_code = self.extra_code

        renews_on: None | str
        if isinstance(self.renews_on, datetime.date):
            renews_on = self.renews_on.isoformat()
        else:
            renews_on = self.renews_on

        renews = self.renews

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "purchase_id": purchase_id,
                "level": level,
                "extra_code": extra_code,
                "renews_on": renews_on,
                "renews": renews,
                "ends_on": ends_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        level = d.pop("level")

        extra_code = d.pop("extra_code")

        def _parse_renews_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                renews_on_type_0 = datetime.date.fromisoformat(data)

                return renews_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        renews_on = _parse_renews_on(d.pop("renews_on"))

        renews = d.pop("renews")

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

        site_lve_state_upgrade_held_type_1 = cls(
            purchase_id=purchase_id,
            level=level,
            extra_code=extra_code,
            renews_on=renews_on,
            renews=renews,
            ends_on=ends_on,
        )

        return site_lve_state_upgrade_held_type_1
