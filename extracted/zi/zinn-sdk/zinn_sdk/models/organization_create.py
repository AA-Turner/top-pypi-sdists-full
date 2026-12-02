from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.org_type import OrgType
from ..types import UNSET, Unset

T = TypeVar("T", bound="OrganizationCreate")


@_attrs_define
class OrganizationCreate:
    """
    Attributes:
        type_ (OrgType): Organization type in the tenancy tree.
        name (str):  Example: Acme Agency.
        parent_org_id (None | Unset | UUID): Defaults to the caller's org when omitted.
        default_currency (str | Unset): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8).
            Default: 'USD'. Example: USD.
    """

    type_: OrgType
    name: str
    parent_org_id: None | Unset | UUID = UNSET
    default_currency: str | Unset = "USD"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        type_ = self.type_.value

        name = self.name

        parent_org_id: None | str | Unset
        if isinstance(self.parent_org_id, Unset):
            parent_org_id = UNSET
        elif isinstance(self.parent_org_id, UUID):
            parent_org_id = str(self.parent_org_id)
        else:
            parent_org_id = self.parent_org_id

        default_currency = self.default_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "name": name,
            }
        )
        if parent_org_id is not UNSET:
            field_dict["parent_org_id"] = parent_org_id
        if default_currency is not UNSET:
            field_dict["default_currency"] = default_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        type_ = OrgType(d.pop("type"))

        name = d.pop("name")

        def _parse_parent_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                parent_org_id_type_0 = UUID(data)

                return parent_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        parent_org_id = _parse_parent_org_id(d.pop("parent_org_id", UNSET))

        default_currency = d.pop("default_currency", UNSET)

        organization_create = cls(
            type_=type_,
            name=name,
            parent_org_id=parent_org_id,
            default_currency=default_currency,
        )

        organization_create.additional_properties = d
        return organization_create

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
