from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReportMediaOffloadProgressBody")


@_attrs_define
class ReportMediaOffloadProgressBody:
    """
    Attributes:
        objects_offloaded (int):
        bytes_offloaded (int):
        plugin_version (str | Unset):
    """

    objects_offloaded: int
    bytes_offloaded: int
    plugin_version: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        objects_offloaded = self.objects_offloaded

        bytes_offloaded = self.bytes_offloaded

        plugin_version = self.plugin_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "objects_offloaded": objects_offloaded,
                "bytes_offloaded": bytes_offloaded,
            }
        )
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        objects_offloaded = d.pop("objects_offloaded")

        bytes_offloaded = d.pop("bytes_offloaded")

        plugin_version = d.pop("plugin_version", UNSET)

        report_media_offload_progress_body = cls(
            objects_offloaded=objects_offloaded,
            bytes_offloaded=bytes_offloaded,
            plugin_version=plugin_version,
        )

        report_media_offload_progress_body.additional_properties = d
        return report_media_offload_progress_body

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
