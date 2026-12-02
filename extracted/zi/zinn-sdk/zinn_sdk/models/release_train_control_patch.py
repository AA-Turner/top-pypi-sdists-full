from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.release_train_control_patch_timing import ReleaseTrainControlPatchTiming
from ..types import UNSET, Unset

T = TypeVar("T", bound="ReleaseTrainControlPatch")


@_attrs_define
class ReleaseTrainControlPatch:
    """
    Attributes:
        enabled (bool | Unset):
        timing (ReleaseTrainControlPatchTiming | Unset):
        window (str | Unset):
        soak_minutes (int | Unset):
        canary_host (str | Unset):
        excluded_hosts (list[str] | Unset):
        status_page (bool | Unset):
    """

    enabled: bool | Unset = UNSET
    timing: ReleaseTrainControlPatchTiming | Unset = UNSET
    window: str | Unset = UNSET
    soak_minutes: int | Unset = UNSET
    canary_host: str | Unset = UNSET
    excluded_hosts: list[str] | Unset = UNSET
    status_page: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        timing: str | Unset = UNSET
        if not isinstance(self.timing, Unset):
            timing = self.timing.value

        window = self.window

        soak_minutes = self.soak_minutes

        canary_host = self.canary_host

        excluded_hosts: list[str] | Unset = UNSET
        if not isinstance(self.excluded_hosts, Unset):
            excluded_hosts = self.excluded_hosts

        status_page = self.status_page

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if timing is not UNSET:
            field_dict["timing"] = timing
        if window is not UNSET:
            field_dict["window"] = window
        if soak_minutes is not UNSET:
            field_dict["soak_minutes"] = soak_minutes
        if canary_host is not UNSET:
            field_dict["canary_host"] = canary_host
        if excluded_hosts is not UNSET:
            field_dict["excluded_hosts"] = excluded_hosts
        if status_page is not UNSET:
            field_dict["status_page"] = status_page

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        _timing = d.pop("timing", UNSET)
        timing: ReleaseTrainControlPatchTiming | Unset
        if isinstance(_timing, Unset):
            timing = UNSET
        else:
            timing = ReleaseTrainControlPatchTiming(_timing)

        window = d.pop("window", UNSET)

        soak_minutes = d.pop("soak_minutes", UNSET)

        canary_host = d.pop("canary_host", UNSET)

        excluded_hosts = cast(list[str], d.pop("excluded_hosts", UNSET))

        status_page = d.pop("status_page", UNSET)

        release_train_control_patch = cls(
            enabled=enabled,
            timing=timing,
            window=window,
            soak_minutes=soak_minutes,
            canary_host=canary_host,
            excluded_hosts=excluded_hosts,
            status_page=status_page,
        )

        release_train_control_patch.additional_properties = d
        return release_train_control_patch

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
