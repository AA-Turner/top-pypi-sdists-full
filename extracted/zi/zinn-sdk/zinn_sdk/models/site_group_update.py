from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_group_update_colour import SiteGroupUpdateColour
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteGroupUpdate")


@_attrs_define
class SiteGroupUpdate:
    """Every field optional; an omitted field is left unchanged.

    Attributes:
        name (str | Unset):
        colour (SiteGroupUpdateColour | Unset):
        notes (str | Unset):
        rule (str | Unset): P3-163 smart group: a sites-list filter as a `GET /v1/sites` query string (`status`,
            `product_line`, `server`, `search`, `domains`, Moz bounds; `org_id` and `group` are dropped). The group's sites
            are whatever matches it when read, so a new matching site joins at once and no membership is stored; adding or
            removing sites by hand is refused (422). Validated like the list: a value the list refuses is refused here.
    """

    name: str | Unset = UNSET
    colour: SiteGroupUpdateColour | Unset = UNSET
    notes: str | Unset = UNSET
    rule: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        colour: str | Unset = UNSET
        if not isinstance(self.colour, Unset):
            colour = self.colour.value

        notes = self.notes

        rule = self.rule

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if colour is not UNSET:
            field_dict["colour"] = colour
        if notes is not UNSET:
            field_dict["notes"] = notes
        if rule is not UNSET:
            field_dict["rule"] = rule

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _colour = d.pop("colour", UNSET)
        colour: SiteGroupUpdateColour | Unset
        if isinstance(_colour, Unset):
            colour = UNSET
        else:
            colour = SiteGroupUpdateColour(_colour)

        notes = d.pop("notes", UNSET)

        rule = d.pop("rule", UNSET)

        site_group_update = cls(
            name=name,
            colour=colour,
            notes=notes,
            rule=rule,
        )

        site_group_update.additional_properties = d
        return site_group_update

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
