from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="OwnPluginUpdatePolicy")


@_attrs_define
class OwnPluginUpdatePolicy:
    """
    Attributes:
        customers_enabled (bool | Unset):
        paused (bool | Unset):
    """

    customers_enabled: bool | Unset = UNSET
    paused: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        customers_enabled = self.customers_enabled

        paused = self.paused

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if customers_enabled is not UNSET:
            field_dict["customers_enabled"] = customers_enabled
        if paused is not UNSET:
            field_dict["paused"] = paused

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        customers_enabled = d.pop("customers_enabled", UNSET)

        paused = d.pop("paused", UNSET)

        own_plugin_update_policy = cls(
            customers_enabled=customers_enabled,
            paused=paused,
        )

        return own_plugin_update_policy
