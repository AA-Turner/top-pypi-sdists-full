from __future__ import annotations

# Python internals
import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

T = TypeVar("T", bound="OrganizationResponse")


@_attrs_define
class OrganizationResponse:
    """
    Attributes:
        created_at (datetime.datetime): When it was created.
        dataplane_id (None | str): Data plane of the organization's workspaces; `null` until a region is set.
        dataplane_url (None | str): Base URL of the organization's data plane, `https://<dataplane_id>.dlthub.com`,
            where the Dataplane, Logs and Telemetry APIs are served; `null` until a region is set.
        description (None | str): Free-text description of the organization; `null` when none is set.
        id (UUID): Unique ID (a UUID).
        name (str): The name of the organization
        updated_at (datetime.datetime): When it was last changed.
    """

    created_at: datetime.datetime
    dataplane_id: None | str
    dataplane_url: None | str
    description: None | str
    id: UUID
    name: str
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_at = self.created_at.isoformat()

        dataplane_id: None | str
        dataplane_id = self.dataplane_id

        dataplane_url: None | str
        dataplane_url = self.dataplane_url

        description: None | str
        description = self.description

        id = str(self.id)

        name = self.name

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created_at": created_at,
                "dataplane_id": dataplane_id,
                "dataplane_url": dataplane_url,
                "description": description,
                "id": id,
                "name": name,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_dataplane_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        dataplane_id = _parse_dataplane_id(d.pop("dataplane_id"))

        def _parse_dataplane_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        dataplane_url = _parse_dataplane_url(d.pop("dataplane_url"))

        def _parse_description(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        description = _parse_description(d.pop("description"))

        id = UUID(d.pop("id"))

        name = d.pop("name")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        organization_response = cls(
            created_at=created_at,
            dataplane_id=dataplane_id,
            dataplane_url=dataplane_url,
            description=description,
            id=id,
            name=name,
            updated_at=updated_at,
        )

        organization_response.additional_properties = d
        return organization_response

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
