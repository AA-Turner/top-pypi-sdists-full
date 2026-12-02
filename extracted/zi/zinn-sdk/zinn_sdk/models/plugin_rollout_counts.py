from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginRolloutCounts")


@_attrs_define
class PluginRolloutCounts:
    """
    Attributes:
        total (int | Unset):
        installed (int | Unset):
        failed (int | Unset):
        unsupported (int | Unset): Sites whose hosting platform cannot install a plugin at all. ⛔ Distinct from `failed`
            — nothing went wrong and a retry cannot help.
        pending (int | Unset):
    """

    total: int | Unset = UNSET
    installed: int | Unset = UNSET
    failed: int | Unset = UNSET
    unsupported: int | Unset = UNSET
    pending: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        installed = self.installed

        failed = self.failed

        unsupported = self.unsupported

        pending = self.pending

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if total is not UNSET:
            field_dict["total"] = total
        if installed is not UNSET:
            field_dict["installed"] = installed
        if failed is not UNSET:
            field_dict["failed"] = failed
        if unsupported is not UNSET:
            field_dict["unsupported"] = unsupported
        if pending is not UNSET:
            field_dict["pending"] = pending

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total", UNSET)

        installed = d.pop("installed", UNSET)

        failed = d.pop("failed", UNSET)

        unsupported = d.pop("unsupported", UNSET)

        pending = d.pop("pending", UNSET)

        plugin_rollout_counts = cls(
            total=total,
            installed=installed,
            failed=failed,
            unsupported=unsupported,
            pending=pending,
        )

        plugin_rollout_counts.additional_properties = d
        return plugin_rollout_counts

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
