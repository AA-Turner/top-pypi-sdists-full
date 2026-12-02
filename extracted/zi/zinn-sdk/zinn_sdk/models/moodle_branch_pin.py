from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.moodle_branch_pin_source import MoodleBranchPinSource

T = TypeVar("T", bound="MoodleBranchPin")


@_attrs_define
class MoodleBranchPin:
    """Whether the site stays on its installed Moodle branch (docs/1160 §10). Following new major versions is the default;
    a site is kept on its branch automatically while a plugin would break on the newest major (`source` `plugins`,
    `held_by` names them) or when the customer chose so. A pinned site still gets its branch's own weekly builds.

        Attributes:
            pinned (bool):
            source (MoodleBranchPinSource):
            branch (None | str): `4.5`; null before the first check.
            held_by (list[str]): Plugins that would break on the newest release on another branch.
    """

    pinned: bool
    source: MoodleBranchPinSource
    branch: None | str
    held_by: list[str]

    def to_dict(self) -> dict[str, Any]:
        pinned = self.pinned

        source = self.source.value

        branch: None | str
        branch = self.branch

        held_by = self.held_by

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "pinned": pinned,
                "source": source,
                "branch": branch,
                "held_by": held_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pinned = d.pop("pinned")

        source = MoodleBranchPinSource(d.pop("source"))

        def _parse_branch(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        branch = _parse_branch(d.pop("branch"))

        held_by = cast(list[str], d.pop("held_by"))

        moodle_branch_pin = cls(
            pinned=pinned,
            source=source,
            branch=branch,
            held_by=held_by,
        )

        return moodle_branch_pin
