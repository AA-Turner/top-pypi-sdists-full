from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminAdsUsageTop")


@_attrs_define
class AdminAdsUsageTop:
    """One of today's busiest usage rows (B11). `connection_id` null = the connect picker's reads for `org_id` (no account
    yet).

        Attributes:
            connection_id (None | UUID):
            org_id (UUID):
            external_id (str):
            label (str):
            house (bool):
            project (str): The Google Cloud project id.
            ops (int):
            requests (int):
            deferred (int):
            exhausted (int):
    """

    connection_id: None | UUID
    org_id: UUID
    external_id: str
    label: str
    house: bool
    project: str
    ops: int
    requests: int
    deferred: int
    exhausted: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id: None | str
        if isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        org_id = str(self.org_id)

        external_id = self.external_id

        label = self.label

        house = self.house

        project = self.project

        ops = self.ops

        requests = self.requests

        deferred = self.deferred

        exhausted = self.exhausted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "org_id": org_id,
                "external_id": external_id,
                "label": label,
                "house": house,
                "project": project,
                "ops": ops,
                "requests": requests,
                "deferred": deferred,
                "exhausted": exhausted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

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

        external_id = d.pop("external_id")

        label = d.pop("label")

        house = d.pop("house")

        project = d.pop("project")

        ops = d.pop("ops")

        requests = d.pop("requests")

        deferred = d.pop("deferred")

        exhausted = d.pop("exhausted")

        admin_ads_usage_top = cls(
            connection_id=connection_id,
            org_id=org_id,
            external_id=external_id,
            label=label,
            house=house,
            project=project,
            ops=ops,
            requests=requests,
            deferred=deferred,
            exhausted=exhausted,
        )

        admin_ads_usage_top.additional_properties = d
        return admin_ads_usage_top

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
