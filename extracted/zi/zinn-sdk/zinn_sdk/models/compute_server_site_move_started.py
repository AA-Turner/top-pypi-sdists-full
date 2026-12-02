from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerSiteMoveStarted")


@_attrs_define
class ComputeServerSiteMoveStarted:
    """
    Attributes:
        site_id (UUID):
        server_id (UUID):
        workflow_id (str): The move's run; the site's own-server card (`getSiteOwnVps`) shows its progress.
    """

    site_id: UUID
    server_id: UUID
    workflow_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        server_id = str(self.server_id)

        workflow_id = self.workflow_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "server_id": server_id,
                "workflow_id": workflow_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        server_id = UUID(d.pop("server_id"))

        workflow_id = d.pop("workflow_id")

        compute_server_site_move_started = cls(
            site_id=site_id,
            server_id=server_id,
            workflow_id=workflow_id,
        )

        compute_server_site_move_started.additional_properties = d
        return compute_server_site_move_started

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
