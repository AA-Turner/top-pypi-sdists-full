from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerSiteResourcesHeldType1")


@_attrs_define
class PartnerSiteResourcesHeldType1:
    """
    Attributes:
        id (UUID): The boost's id — what `cancelPartnerBoost` takes. Canonical.
        purchase_id (UUID): Always equal to `id`; kept because the dashboard's shape names it this way. Prefer `id`.
        level (int):
        extra_code (str):
        renews_on (datetime.date | None): The next renewal date; `null` when nothing renews (a $0 boost never bills, and
            a boost whose removal is scheduled stops renewing).
        renews (bool): `true` exactly when `renews_on` is set.
        ends_on (datetime.date | None): The last day a paid boost works once its removal is scheduled. `null` while it
            renews, and for a $0 boost (a comp or test settlement), which has no end.
    """

    id: UUID
    purchase_id: UUID
    level: int
    extra_code: str
    renews_on: datetime.date | None
    renews: bool
    ends_on: datetime.date | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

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
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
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
        id = UUID(d.pop("id"))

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

        partner_site_resources_held_type_1 = cls(
            id=id,
            purchase_id=purchase_id,
            level=level,
            extra_code=extra_code,
            renews_on=renews_on,
            renews=renews,
            ends_on=ends_on,
        )

        partner_site_resources_held_type_1.additional_properties = d
        return partner_site_resources_held_type_1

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
