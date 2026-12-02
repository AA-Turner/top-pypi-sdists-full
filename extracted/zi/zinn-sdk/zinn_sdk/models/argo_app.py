from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ArgoApp")


@_attrs_define
class ArgoApp:
    """
    Attributes:
        name (str):
        sync_status (str):  Example: Synced.
        health_status (str):  Example: Healthy.
        autosync_enabled (bool):
        needs_attention (bool):
    """

    name: str
    sync_status: str
    health_status: str
    autosync_enabled: bool
    needs_attention: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        sync_status = self.sync_status

        health_status = self.health_status

        autosync_enabled = self.autosync_enabled

        needs_attention = self.needs_attention

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "sync_status": sync_status,
                "health_status": health_status,
                "autosync_enabled": autosync_enabled,
                "needs_attention": needs_attention,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        sync_status = d.pop("sync_status")

        health_status = d.pop("health_status")

        autosync_enabled = d.pop("autosync_enabled")

        needs_attention = d.pop("needs_attention")

        argo_app = cls(
            name=name,
            sync_status=sync_status,
            health_status=health_status,
            autosync_enabled=autosync_enabled,
            needs_attention=needs_attention,
        )

        argo_app.additional_properties = d
        return argo_app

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
