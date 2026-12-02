from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminAdsUsageRowsItem")


@_attrs_define
class AdminAdsUsageRowsItem:
    """
    Attributes:
        day (datetime.date):
        ops (int): Operations as Google counts them (a search is one, its later pages free; one per mutate operation).
        requests (int):
        deferred (int): Requests our bucket refused (deferred to Google's reset).
        exhausted (int): Requests Google refused with RESOURCE_EXHAUSTED (B11).
        connection_id (None | UUID): Null for the connect picker's reads (no connection yet).
        org_id (UUID):
        project (str): The Google Cloud project id.
    """

    day: datetime.date
    ops: int
    requests: int
    deferred: int
    exhausted: int
    connection_id: None | UUID
    org_id: UUID
    project: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        ops = self.ops

        requests = self.requests

        deferred = self.deferred

        exhausted = self.exhausted

        connection_id: None | str
        if isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        org_id = str(self.org_id)

        project = self.project

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "ops": ops,
                "requests": requests,
                "deferred": deferred,
                "exhausted": exhausted,
                "connection_id": connection_id,
                "org_id": org_id,
                "project": project,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        ops = d.pop("ops")

        requests = d.pop("requests")

        deferred = d.pop("deferred")

        exhausted = d.pop("exhausted")

        def _parse_connection_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id"))

        org_id = UUID(d.pop("org_id"))

        project = d.pop("project")

        admin_ads_usage_rows_item = cls(
            day=day,
            ops=ops,
            requests=requests,
            deferred=deferred,
            exhausted=exhausted,
            connection_id=connection_id,
            org_id=org_id,
            project=project,
        )

        admin_ads_usage_rows_item.additional_properties = d
        return admin_ads_usage_rows_item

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
