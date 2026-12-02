from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartSiteMoodleUpgradeBody")


@_attrs_define
class StartSiteMoodleUpgradeBody:
    """
    Attributes:
        target_release (None | str | Unset): The offered release (`available.release`), or null for it.
    """

    target_release: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        target_release: None | str | Unset
        if isinstance(self.target_release, Unset):
            target_release = UNSET
        else:
            target_release = self.target_release

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if target_release is not UNSET:
            field_dict["target_release"] = target_release

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_target_release(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        target_release = _parse_target_release(d.pop("target_release", UNSET))

        start_site_moodle_upgrade_body = cls(
            target_release=target_release,
        )

        return start_site_moodle_upgrade_body
