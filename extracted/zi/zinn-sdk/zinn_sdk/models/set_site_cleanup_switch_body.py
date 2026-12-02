from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteCleanupSwitchBody")


@_attrs_define
class SetSiteCleanupSwitchBody:
    """
    Attributes:
        enabled (bool):
        trial_purge_live (bool | Unset):
    """

    enabled: bool
    trial_purge_live: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        trial_purge_live = self.trial_purge_live

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if trial_purge_live is not UNSET:
            field_dict["trial_purge_live"] = trial_purge_live

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        trial_purge_live = d.pop("trial_purge_live", UNSET)

        set_site_cleanup_switch_body = cls(
            enabled=enabled,
            trial_purge_live=trial_purge_live,
        )

        set_site_cleanup_switch_body.additional_properties = d
        return set_site_cleanup_switch_body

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
