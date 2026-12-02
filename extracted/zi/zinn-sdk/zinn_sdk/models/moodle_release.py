from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="MoodleRelease")


@_attrs_define
class MoodleRelease:
    """One Moodle release (s1014, docs/1160).

    Attributes:
        version (str): Moodle's internal version, e.g. 2025100604.00.
        release (str): The human release, e.g. 5.2.4+ (Build: 20261024).
        branch (str): The branch, e.g. 5.2.
    """

    version: str
    release: str
    branch: str

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        release = self.release

        branch = self.branch

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "version": version,
                "release": release,
                "branch": branch,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        release = d.pop("release")

        branch = d.pop("branch")

        moodle_release = cls(
            version=version,
            release=release,
            branch=branch,
        )

        return moodle_release
