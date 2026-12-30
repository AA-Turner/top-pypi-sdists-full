from __future__ import annotations

# Python internals
import datetime
from collections.abc import Mapping
from typing import (
    Any,
    Literal,
    Self,
    TypeVar,
    cast,
)
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SecretPublicVariable")


@_attrs_define
class SecretPublicVariable:
    """
    Attributes:
        created_at (datetime.datetime): When the variable was created
        created_by (UUID): ID of the user who created the variable.
        name (str): Environment variable name
        type_ (Literal['secret']): `secret`: write-only; listing returns `value: null`, but runs still receive it.
        updated_at (datetime.datetime): When the variable was last updated
        updated_by (UUID): ID of the user who last updated the variable.
        value (None | str | Unset): Always `null` for a secret
    """

    created_at: datetime.datetime
    created_by: UUID
    name: str
    type_: Literal["secret"]
    updated_at: datetime.datetime
    updated_by: UUID
    value: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_at = self.created_at.isoformat()

        created_by = str(self.created_by)

        name = self.name

        type_ = self.type_

        updated_at = self.updated_at.isoformat()

        updated_by = str(self.updated_by)

        value: None | str | Unset
        if isinstance(self.value, Unset):
            value = UNSET
        else:
            value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created_at": created_at,
                "created_by": created_by,
                "name": name,
                "type": type_,
                "updated_at": updated_at,
                "updated_by": updated_by,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        created_by = UUID(d.pop("created_by"))

        name = d.pop("name")

        type_ = cast(Literal["secret"], d.pop("type"))
        if type_ != "secret":
            raise ValueError(f"type must match const 'secret', got '{type_}'")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        updated_by = UUID(d.pop("updated_by"))

        def _parse_value(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        value = _parse_value(d.pop("value", UNSET))

        secret_public_variable = cls(
            created_at=created_at,
            created_by=created_by,
            name=name,
            type_=type_,
            updated_at=updated_at,
            updated_by=updated_by,
            value=value,
        )

        secret_public_variable.additional_properties = d
        return secret_public_variable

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
