from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminFootprintOverviewPlatformIssuesItemsItem")


@_attrs_define
class AdminFootprintOverviewPlatformIssuesItemsItem:
    """
    Attributes:
        org_id (UUID):
        org_name (str):
        run_id (UUID):
        code (str):
        severity (str):
        count (int):
        domains (list[str]): Up to 50; `count` is the true number.
        found_at (datetime.datetime | None | Unset):
    """

    org_id: UUID
    org_name: str
    run_id: UUID
    code: str
    severity: str
    count: int
    domains: list[str]
    found_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        org_name = self.org_name

        run_id = str(self.run_id)

        code = self.code

        severity = self.severity

        count = self.count

        domains = self.domains

        found_at: None | str | Unset
        if isinstance(self.found_at, Unset):
            found_at = UNSET
        elif isinstance(self.found_at, datetime.datetime):
            found_at = self.found_at.isoformat()
        else:
            found_at = self.found_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
                "run_id": run_id,
                "code": code,
                "severity": severity,
                "count": count,
                "domains": domains,
            }
        )
        if found_at is not UNSET:
            field_dict["found_at"] = found_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        run_id = UUID(d.pop("run_id"))

        code = d.pop("code")

        severity = d.pop("severity")

        count = d.pop("count")

        domains = cast(list[str], d.pop("domains"))

        def _parse_found_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                found_at_type_0 = datetime.datetime.fromisoformat(data)

                return found_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        found_at = _parse_found_at(d.pop("found_at", UNSET))

        admin_footprint_overview_platform_issues_items_item = cls(
            org_id=org_id,
            org_name=org_name,
            run_id=run_id,
            code=code,
            severity=severity,
            count=count,
            domains=domains,
            found_at=found_at,
        )

        admin_footprint_overview_platform_issues_items_item.additional_properties = d
        return admin_footprint_overview_platform_issues_items_item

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
