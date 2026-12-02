from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_footprint_run import AdminFootprintRun


T = TypeVar("T", bound="AdminFootprintOverviewAccountsItemsItem")


@_attrs_define
class AdminFootprintOverviewAccountsItemsItem:
    """
    Attributes:
        org_id (UUID):
        org_name (str):
        next_run_at (datetime.datetime | None | Unset):
        latest (AdminFootprintRun | None | Unset):
    """

    org_id: UUID
    org_name: str
    next_run_at: datetime.datetime | None | Unset = UNSET
    latest: AdminFootprintRun | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_footprint_run import AdminFootprintRun  # noqa: PLC0415

        org_id = str(self.org_id)

        org_name = self.org_name

        next_run_at: None | str | Unset
        if isinstance(self.next_run_at, Unset):
            next_run_at = UNSET
        elif isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        latest: dict[str, Any] | None | Unset
        if isinstance(self.latest, Unset):
            latest = UNSET
        elif isinstance(self.latest, AdminFootprintRun):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
            }
        )
        if next_run_at is not UNSET:
            field_dict["next_run_at"] = next_run_at
        if latest is not UNSET:
            field_dict["latest"] = latest

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_footprint_run import AdminFootprintRun  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        def _parse_next_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at", UNSET))

        def _parse_latest(data: object) -> AdminFootprintRun | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_1 = AdminFootprintRun.from_dict(data)

                return latest_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminFootprintRun | None | Unset, data)

        latest = _parse_latest(d.pop("latest", UNSET))

        admin_footprint_overview_accounts_items_item = cls(
            org_id=org_id,
            org_name=org_name,
            next_run_at=next_run_at,
            latest=latest,
        )

        admin_footprint_overview_accounts_items_item.additional_properties = d
        return admin_footprint_overview_accounts_items_item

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
