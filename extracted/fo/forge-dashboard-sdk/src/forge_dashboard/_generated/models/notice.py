from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset






T = TypeVar("T", bound="Notice")



@_attrs_define
class Notice:
    """ A reason as a row shows it in a box: a title of a few words and one
    short line. A sentence that would name the forge says "the forge", and
    the page puts the forge's label in its place.

        Attributes:
            level (str): How serious it is. Treat one you don't know as `warning`.
            title (str):
            line (str):
            unanswered_line (str | Unset): Show this in place of `line` while the forge isn't answering, when
                `line` would ask for something that can't be done then.
     """

    level: str
    title: str
    line: str
    unanswered_line: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        level = self.level

        title = self.title

        line = self.line

        unanswered_line = self.unanswered_line


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "level": level,
            "title": title,
            "line": line,
        })
        if unanswered_line is not UNSET:
            field_dict["unansweredLine"] = unanswered_line

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        level = d.pop("level")

        title = d.pop("title")

        line = d.pop("line")

        unanswered_line = d.pop("unansweredLine", UNSET)

        notice = cls(
            level=level,
            title=title,
            line=line,
            unanswered_line=unanswered_line,
        )


        notice.additional_properties = d
        return notice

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
