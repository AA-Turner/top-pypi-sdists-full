from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteApplicationSwitchesSwitches")


@_attrs_define
class SiteApplicationSwitchesSwitches:
    """
    Attributes:
        debug (bool | Unset):
        maintenance (bool | Unset):
    """

    debug: bool | Unset = UNSET
    maintenance: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        debug = self.debug

        maintenance = self.maintenance

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if debug is not UNSET:
            field_dict["debug"] = debug
        if maintenance is not UNSET:
            field_dict["maintenance"] = maintenance

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        debug = d.pop("debug", UNSET)

        maintenance = d.pop("maintenance", UNSET)

        site_application_switches_switches = cls(
            debug=debug,
            maintenance=maintenance,
        )

        return site_application_switches_switches
