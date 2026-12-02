from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceValuationSwitch")


@_attrs_define
class MarketplaceValuationSwitch:
    """
    Attributes:
        enabled (bool):
        pilot_org_ids (list[UUID]):
        pilot_vendors (int): Sellers (vendors) of the pilot organisations.
        changed_by (str | Unset):
        changed_at (datetime.datetime | None | Unset):
    """

    enabled: bool
    pilot_org_ids: list[UUID]
    pilot_vendors: int
    changed_by: str | Unset = UNSET
    changed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        pilot_org_ids = []
        for pilot_org_ids_item_data in self.pilot_org_ids:
            pilot_org_ids_item = str(pilot_org_ids_item_data)
            pilot_org_ids.append(pilot_org_ids_item)

        pilot_vendors = self.pilot_vendors

        changed_by = self.changed_by

        changed_at: None | str | Unset
        if isinstance(self.changed_at, Unset):
            changed_at = UNSET
        elif isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "pilot_org_ids": pilot_org_ids,
                "pilot_vendors": pilot_vendors,
            }
        )
        if changed_by is not UNSET:
            field_dict["changed_by"] = changed_by
        if changed_at is not UNSET:
            field_dict["changed_at"] = changed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        pilot_org_ids = []
        _pilot_org_ids = d.pop("pilot_org_ids")
        for pilot_org_ids_item_data in _pilot_org_ids:
            pilot_org_ids_item = UUID(pilot_org_ids_item_data)

            pilot_org_ids.append(pilot_org_ids_item)

        pilot_vendors = d.pop("pilot_vendors")

        changed_by = d.pop("changed_by", UNSET)

        def _parse_changed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        changed_at = _parse_changed_at(d.pop("changed_at", UNSET))

        marketplace_valuation_switch = cls(
            enabled=enabled,
            pilot_org_ids=pilot_org_ids,
            pilot_vendors=pilot_vendors,
            changed_by=changed_by,
            changed_at=changed_at,
        )

        marketplace_valuation_switch.additional_properties = d
        return marketplace_valuation_switch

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
