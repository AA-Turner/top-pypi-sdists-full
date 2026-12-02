from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SetOverviewShortcutsBody")


@_attrs_define
class SetOverviewShortcutsBody:
    """
    Attributes:
        shortcuts (list[str]): Dashboard navigation ids, in the order the cards appear. Opaque to the engine: it bounds
            the count, the length and the charset and stores the rest verbatim, because the section list is the client's nav
            tree and a copy of it here would start refusing pages shipped after the copy was made.

            The cap is a BOUND, not a product opinion. The owner asked for "6-10 preset shortcuts" — that is where a new
            account starts, and it lives in the client beside the tree the presets name. 24 is three rows of eight: past any
            grid a person would keep, and nowhere near a payload worth worrying about on a user row.
    """

    shortcuts: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        shortcuts = self.shortcuts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "shortcuts": shortcuts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        shortcuts = cast(list[str], d.pop("shortcuts"))

        set_overview_shortcuts_body = cls(
            shortcuts=shortcuts,
        )

        set_overview_shortcuts_body.additional_properties = d
        return set_overview_shortcuts_body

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
