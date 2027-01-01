from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.definition_owner import DefinitionOwner
from ..models.property_type import PropertyType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.date_settings import DateSettings
    from ..models.number_settings import NumberSettings
    from ..models.select_settings import SelectSettings


T = TypeVar("T", bound="EntityProperty")


@_attrs_define
class EntityProperty:
    """A property of an entity, as the session's workspace reads it: Olyzon's
    or the workspace's. Live (`@live`): each change is published to the
    org's members.

        Attributes:
            id (str): A property's ID: `prp_` and a UUIDv7, its workspace's own.
            org (str): The workspace it is read in (Clerk org).
            entity (str): An entity's key: a snake_case word, its instances' entity, never changed; a workspace's starts
                with `x_`.
            key (str): A property's key: a camelCase word, its values' key. Never changes.
            name (str): A property's name, the label people see: stored trimmed.
            owner (DefinitionOwner): Whose definition it is: Olyzon's (written by shady-provisioning), or the workspace's.
            required (bool): Whether every instance has a value.
            type_ (PropertyType): What a property holds.
            created_by (str): Who created it: `provisioning` for Olyzon's, which no one else changes.
            created_at (datetime.datetime):
            updated_at (datetime.datetime):
            version (int): 1 at its creation, one more at each change: its `ETag`.
            description (str | Unset): What an entity or a relation is, to people and to the agent.
            select (SelectSettings | Unset): A select's settings.
            number (NumberSettings | Unset): A number's settings.
            date (DateSettings | Unset): A date's settings.
    """

    id: str
    org: str
    entity: str
    key: str
    name: str
    owner: DefinitionOwner
    required: bool
    type_: PropertyType
    created_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int
    description: str | Unset = UNSET
    select: SelectSettings | Unset = UNSET
    number: NumberSettings | Unset = UNSET
    date: DateSettings | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.date_settings import DateSettings  # noqa: PLC0415
        from ..models.number_settings import NumberSettings  # noqa: PLC0415
        from ..models.select_settings import SelectSettings  # noqa: PLC0415

        id = self.id

        org = self.org

        entity = self.entity

        key = self.key

        name = self.name

        owner = self.owner.value

        required = self.required

        type_ = self.type_.value

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        version = self.version

        description = self.description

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
                "id": id,
                "org": org,
                "entity": entity,
                "key": key,
                "name": name,
                "owner": owner,
                "required": required,
                "type": type_,
                "createdBy": created_by,
                "createdAt": created_at,
                "updatedAt": updated_at,
                "version": version,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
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
        from ..models.number_settings import NumberSettings  # noqa: PLC0415
        from ..models.select_settings import SelectSettings  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        org = d.pop("org")

        entity = d.pop("entity")

        key = d.pop("key")

        name = d.pop("name")

        owner = DefinitionOwner(d.pop("owner"))

        required = d.pop("required")

        type_ = PropertyType(d.pop("type"))

        created_by = d.pop("createdBy")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updatedAt"))

        version = d.pop("version")

        description = d.pop("description", UNSET)

        _select = d.pop("select", UNSET)
        select: SelectSettings | Unset
        if isinstance(_select, Unset):
            select = UNSET
        else:
            select = SelectSettings.from_dict(_select)

        _number = d.pop("number", UNSET)
        number: NumberSettings | Unset
        if isinstance(_number, Unset):
            number = UNSET
        else:
            number = NumberSettings.from_dict(_number)

        _date = d.pop("date", UNSET)
        date: DateSettings | Unset
        if isinstance(_date, Unset):
            date = UNSET
        else:
            date = DateSettings.from_dict(_date)

        entity_property = cls(
            id=id,
            org=org,
            entity=entity,
            key=key,
            name=name,
            owner=owner,
            required=required,
            type_=type_,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
            version=version,
            description=description,
            select=select,
            number=number,
            date=date,
        )

        entity_property.additional_properties = d
        return entity_property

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
