from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_seo_health_held_orgs_item_org import AdminSeoHealthHeldOrgsItemOrg


T = TypeVar("T", bound="AdminSeoHealthHeldOrgsItem")


@_attrs_define
class AdminSeoHealthHeldOrgsItem:
    """
    Attributes:
        org (AdminSeoHealthHeldOrgsItemOrg):
        held_since (datetime.datetime):
        needed_micros (int):
        notified_at (datetime.datetime | None):
    """

    org: AdminSeoHealthHeldOrgsItemOrg
    held_since: datetime.datetime
    needed_micros: int
    notified_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org = self.org.to_dict()

        held_since = self.held_since.isoformat()

        needed_micros = self.needed_micros

        notified_at: None | str
        if isinstance(self.notified_at, datetime.datetime):
            notified_at = self.notified_at.isoformat()
        else:
            notified_at = self.notified_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org": org,
                "held_since": held_since,
                "needed_micros": needed_micros,
                "notified_at": notified_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_seo_health_held_orgs_item_org import AdminSeoHealthHeldOrgsItemOrg  # noqa: PLC0415

        d = dict(src_dict)
        org = AdminSeoHealthHeldOrgsItemOrg.from_dict(d.pop("org"))

        held_since = datetime.datetime.fromisoformat(d.pop("held_since"))

        needed_micros = d.pop("needed_micros")

        def _parse_notified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        notified_at = _parse_notified_at(d.pop("notified_at"))

        admin_seo_health_held_orgs_item = cls(
            org=org,
            held_since=held_since,
            needed_micros=needed_micros,
            notified_at=notified_at,
        )

        admin_seo_health_held_orgs_item.additional_properties = d
        return admin_seo_health_held_orgs_item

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
