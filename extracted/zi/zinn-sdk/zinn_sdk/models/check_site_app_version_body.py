from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CheckSiteAppVersionBody")


@_attrs_define
class CheckSiteAppVersionBody:
    """
    Attributes:
        force (bool | Unset): Re-read even when the last reading is fresh ("Check again"). Default: False.
    """

    force: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        force = self.force

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if force is not UNSET:
            field_dict["force"] = force

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        force = d.pop("force", UNSET)

        check_site_app_version_body = cls(
            force=force,
        )

        return check_site_app_version_body
