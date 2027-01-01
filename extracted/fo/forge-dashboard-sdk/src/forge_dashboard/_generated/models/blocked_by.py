from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.blocker import Blocker





T = TypeVar("T", bound="BlockedBy")



@_attrs_define
class BlockedBy:
    """ What still blocks an issue. Left out for an issue nothing open blocks,
    and in a repository with dependencies turned off. A blocker that is
    closed doesn't count. On GitHub it comes with the issue list. Forgejo
    takes a read per issue, kept while an issue without dependencies is
    unchanged.

        Attributes:
            open_ (int): Blockers still open, listed or not.
            blockers (list[Blocker] | Unset): The first open blockers the forge named, at most three. Fewer than
                `open` when there are more, or when a closed blocker came first, so
                a client says "and 1 more" from the difference.
     """

    open_: int
    blockers: list[Blocker] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.blocker import Blocker # noqa: PLC0415
        open_ = self.open_

        blockers: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.blockers, Unset):
            blockers = []
            for blockers_item_data in self.blockers:
                blockers_item = blockers_item_data.to_dict()
                blockers.append(blockers_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "open": open_,
        })
        if blockers is not UNSET:
            field_dict["blockers"] = blockers

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.blocker import Blocker # noqa: PLC0415
        d = dict(src_dict)
        open_ = d.pop("open")

        _blockers = d.pop("blockers", UNSET)
        blockers: list[Blocker] | Unset = UNSET
        if _blockers is not UNSET:
            blockers = []
            for blockers_item_data in _blockers:
                blockers_item = Blocker.from_dict(blockers_item_data)



                blockers.append(blockers_item)


        blocked_by = cls(
            open_=open_,
            blockers=blockers,
        )


        blocked_by.additional_properties = d
        return blocked_by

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
