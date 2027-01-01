from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.property_type import PropertyType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.date_settings import DateSettings
    from ..models.new_number_settings import NewNumberSettings
    from ..models.new_select_settings import NewSelectSettings


T = TypeVar("T", bound="NewEntityProperty")


@_attrs_define
class NewEntityProperty:
    """A workspace's property to create on an entity: its settings given with
    its type only (`select` for a select, `number` for a number, `date` for a
    date).

        Attributes:
            key (str): A property's key: a camelCase word, its values' key. Never changes.
            name (str): A property's name, the label people see: stored trimmed.
            type_ (PropertyType): What a property holds.
            description (str | Unset): What an entity or a relation is, to people and to the agent.
            required (bool | Unset): Whether every instance has a value: 409 while one lacks it. Default: False.
            select (NewSelectSettings | Unset): A select's settings, at a property's creation.
            number (NewNumberSettings | Unset): A number's settings, at a property's creation.
            date (DateSettings | Unset): A date's settings.
    """

    key: str
    name: str
    type_: PropertyType
    description: str | Unset = UNSET
    required: bool | Unset = False
    select: NewSelectSettings | Unset = UNSET
    number: NewNumberSettings | Unset = UNSET
    date: DateSettings | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.date_settings import DateSettings  # noqa: PLC0415
        from ..models.new_number_settings import NewNumberSettings  # noqa: PLC0415
        from ..models.new_select_settings import NewSelectSettings  # noqa: PLC0415

        key = self.key

        name = self.name

        type_ = self.type_.value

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
        field_dict.update(
            {
                "key": key,
                "name": name,
                "type": type_,
            }
        )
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
        from ..models.date_settings import DateSettings  # noqa: PLC0415
        from ..models.new_number_settings import NewNumberSettings  # noqa: PLC0415
        from ..models.new_select_settings import NewSelectSettings  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        name = d.pop("name")

        type_ = PropertyType(d.pop("type"))

        description = d.pop("description", UNSET)

        required = d.pop("required", UNSET)

        _select = d.pop("select", UNSET)
        select: NewSelectSettings | Unset
        if isinstance(_select, Unset):
            select = UNSET
        else:
            select = NewSelectSettings.from_dict(_select)

        _number = d.pop("number", UNSET)
        number: NewNumberSettings | Unset
        if isinstance(_number, Unset):
            number = UNSET
        else:
            number = NewNumberSettings.from_dict(_number)

        _date = d.pop("date", UNSET)
        date: DateSettings | Unset
        if isinstance(_date, Unset):
            date = UNSET
        else:
            date = DateSettings.from_dict(_date)

        new_entity_property = cls(
            key=key,
            name=name,
            type_=type_,
            description=description,
            required=required,
            select=select,
            number=number,
            date=date,
        )

        new_entity_property.additional_properties = d
        return new_entity_property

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
