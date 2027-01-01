from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="MainBranchUnreleased")



@_attrs_define
class MainBranchUnreleased:
    """ The commits on a default branch that aren't in its latest release.

        Attributes:
            commits (int): How many commits the branch is ahead of the release's tag. 0 when unknown is true.
            oldest_committed_at (datetime.datetime | None): When the oldest of those commits was committed, or null when the
                forge didn't say.
            unknown (bool | Unset): True when the forge couldn't be asked and nothing read earlier
                answers for this release, so the branch may be ahead by any number.
                Absent otherwise.
     """

    commits: int
    oldest_committed_at: datetime.datetime | None
    unknown: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        commits = self.commits

        oldest_committed_at: None | str
        if isinstance(self.oldest_committed_at, datetime.datetime):
            oldest_committed_at = self.oldest_committed_at.isoformat()
        else:
            oldest_committed_at = self.oldest_committed_at

        unknown = self.unknown


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "commits": commits,
            "oldestCommittedAt": oldest_committed_at,
        })
        if unknown is not UNSET:
            field_dict["unknown"] = unknown

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        commits = d.pop("commits")

        def _parse_oldest_committed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                oldest_committed_at_type_0 = datetime.datetime.fromisoformat(data)



                return oldest_committed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        oldest_committed_at = _parse_oldest_committed_at(d.pop("oldestCommittedAt"))


        unknown = d.pop("unknown", UNSET)

        main_branch_unreleased = cls(
            commits=commits,
            oldest_committed_at=oldest_committed_at,
            unknown=unknown,
        )


        main_branch_unreleased.additional_properties = d
        return main_branch_unreleased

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
