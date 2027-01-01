from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="HiddenDraftsByKind")



@_attrs_define
class HiddenDraftsByKind:
    """ How many draft pull requests the board left out, by `kind`. Always
    present, with zeros when there is nothing hidden or the request set
    `includeDrafts=true`.

        Attributes:
            regular (int):
            dependency (int):
            release (int):
     """

    regular: int
    dependency: int
    release: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        regular = self.regular

        dependency = self.dependency

        release = self.release


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "regular": regular,
            "dependency": dependency,
            "release": release,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        regular = d.pop("regular")

        dependency = d.pop("dependency")

        release = d.pop("release")

        hidden_drafts_by_kind = cls(
            regular=regular,
            dependency=dependency,
            release=release,
        )


        hidden_drafts_by_kind.additional_properties = d
        return hidden_drafts_by_kind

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
