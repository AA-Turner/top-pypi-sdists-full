from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.run_admin_google_ads_sync_response_202_mode import RunAdminGoogleAdsSyncResponse202Mode

T = TypeVar("T", bound="RunAdminGoogleAdsSyncResponse202")


@_attrs_define
class RunAdminGoogleAdsSyncResponse202:
    """
    Attributes:
        already_running (bool):
        mode (RunAdminGoogleAdsSyncResponse202Mode):
    """

    already_running: bool
    mode: RunAdminGoogleAdsSyncResponse202Mode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        already_running = self.already_running

        mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "already_running": already_running,
                "mode": mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        already_running = d.pop("already_running")

        mode = RunAdminGoogleAdsSyncResponse202Mode(d.pop("mode"))

        run_admin_google_ads_sync_response_202 = cls(
            already_running=already_running,
            mode=mode,
        )

        run_admin_google_ads_sync_response_202.additional_properties = d
        return run_admin_google_ads_sync_response_202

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
