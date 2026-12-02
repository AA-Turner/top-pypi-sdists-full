from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.moodle_refusal import MoodleRefusal


T = TypeVar("T", bound="MoodleBlockedRelease")


@_attrs_define
class MoodleBlockedRelease:
    """A newer Moodle release this server cannot run, and why.

    Attributes:
        release (str):
        branch (str):
        refusal (MoodleRefusal): Why a Moodle upgrade cannot run. `key` is `refusal.moodleUpgrade.<camel>`; `params`
            fill it; `message` is the English fallback.
    """

    release: str
    branch: str
    refusal: MoodleRefusal

    def to_dict(self) -> dict[str, Any]:
        release = self.release

        branch = self.branch

        refusal = self.refusal.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "release": release,
                "branch": branch,
                "refusal": refusal,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.moodle_refusal import MoodleRefusal  # noqa: PLC0415

        d = dict(src_dict)
        release = d.pop("release")

        branch = d.pop("branch")

        refusal = MoodleRefusal.from_dict(d.pop("refusal"))

        moodle_blocked_release = cls(
            release=release,
            branch=branch,
            refusal=refusal,
        )

        return moodle_blocked_release
