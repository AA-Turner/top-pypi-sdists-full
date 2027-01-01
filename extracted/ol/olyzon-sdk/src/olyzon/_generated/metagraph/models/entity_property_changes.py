from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.date_changes import DateChanges
    from ..models.number_changes import NumberChanges
    from ..models.select_changes import SelectChanges


T = TypeVar("T", bound="EntityPropertyChanges")


@_attrs_define
class EntityPropertyChanges:
    """Changes to a workspace's property: only the fields given change; `null`
    clears its description. Its key and type never change; a narrower rule
    holds for later writes, never for stored values.

        Attributes:
            name (str | Unset): A property's name, the label people see: stored trimmed.
            description (None | str | Unset):
            required (bool | Unset): `true` is a 409 while an instance lacks a value.
            select (SelectChanges | Unset): A select's changes: `options` the whole new list, none left out. Its `multiple`
                never changes.
            number (NumberChanges | Unset): A number's changes: `null` clears a bound.
            date (DateChanges | Unset): A date's changes: `null` clears `notBefore`.
    """

    name: str | Unset = UNSET
    description: None | str | Unset = UNSET
    required: bool | Unset = UNSET
    select: SelectChanges | Unset = UNSET
    number: NumberChanges | Unset = UNSET
    date: DateChanges | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.date_changes import DateChanges  # noqa: PLC0415
        from ..models.number_changes import NumberChanges  # noqa: PLC0415
        from ..models.select_changes import SelectChanges  # noqa: PLC0415

        name = self.name

        description: None | str | Unset
        if isinstance(self.description, Unset):
            description = UNSET
        else:
            description = self.description

        required = self.required

        select: dict[str, Any] | Unset = UNSET
        if not isinstance(self.select, Unset):
            select = self.select.to_dict()

        number: dict[str, Any] | Unset = UNSET
        if not isinstance(self.number, Unset):
            number = self.number.to_dict()

        date: dict[str, Any] | Unset = UNSET
        if not isinstance(self.date, Unset):
            date = self.date.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if description is not UNSET:
            field_dict["description"] = description
        if required is not UNSET:
            field_dict["required"] = required
        if select is not UNSET:
            field_dict["select"] = select
        if number is not UNSET:
            field_dict["number"] = number
        if date is not UNSET:
            field_dict["date"] = date

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.date_changes import DateChanges  # noqa: PLC0415
        from ..models.number_changes import NumberChanges  # noqa: PLC0415
        from ..models.select_changes import SelectChanges  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        def _parse_description(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        description = _parse_description(d.pop("description", UNSET))

        required = d.pop("required", UNSET)

        _select = d.pop("select", UNSET)
        select: SelectChanges | Unset
        if isinstance(_select, Unset):
            select = UNSET
        else:
            select = SelectChanges.from_dict(_select)

        _number = d.pop("number", UNSET)
        number: NumberChanges | Unset
        if isinstance(_number, Unset):
            number = UNSET
        else:
            number = NumberChanges.from_dict(_number)

        _date = d.pop("date", UNSET)
        date: DateChanges | Unset
        if isinstance(_date, Unset):
            date = UNSET
        else:
            date = DateChanges.from_dict(_date)

        entity_property_changes = cls(
            name=name,
            description=description,
            required=required,
            select=select,
            number=number,
            date=date,
        )

        entity_property_changes.additional_properties = d
        return entity_property_changes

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
