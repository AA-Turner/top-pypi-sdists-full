from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.start_plugin_guard_scan_response_202_mode import StartPluginGuardScanResponse202Mode

T = TypeVar("T", bound="StartPluginGuardScanResponse202")


@_attrs_define
class StartPluginGuardScanResponse202:
    """
    Attributes:
        workflow_id (str):
        mode (StartPluginGuardScanResponse202Mode):
    """

    workflow_id: str
    mode: StartPluginGuardScanResponse202Mode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        workflow_id = self.workflow_id

        mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workflow_id": workflow_id,
                "mode": mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        workflow_id = d.pop("workflow_id")

        mode = StartPluginGuardScanResponse202Mode(d.pop("mode"))

        start_plugin_guard_scan_response_202 = cls(
            workflow_id=workflow_id,
            mode=mode,
        )

        start_plugin_guard_scan_response_202.additional_properties = d
        return start_plugin_guard_scan_response_202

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
