from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.menu_section import MenuSection
from ..models.org_type import OrgType
from ..models.organization_status import OrganizationStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="Organization")


@_attrs_define
class Organization:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        type_ (OrgType): Organization type in the tenancy tree.
        name (str):  Example: Acme Agency.
        default_currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example:
            USD.
        status (OrganizationStatus):
        created_at (datetime.datetime):
        parent_org_id (None | Unset | UUID): Parent in the tenancy tree; null for a top-level org.
        brand_id (None | str | Unset): White-label brand applied to this org's surfaces.
        hidden_menu_sections (list[MenuSection] | Unset): Dashboard menu sections this organization's console does not
            show (set by staff, `setAdminOrgMenuVisibility`). Presentation only: every endpoint keeps its own permission
            check. Empty or absent = the normal menu.
    """

    id: UUID
    type_: OrgType
    name: str
    default_currency: str
    status: OrganizationStatus
    created_at: datetime.datetime
    parent_org_id: None | Unset | UUID = UNSET
    brand_id: None | str | Unset = UNSET
    hidden_menu_sections: list[MenuSection] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        type_ = self.type_.value

        name = self.name

        default_currency = self.default_currency

        status = self.status.value

        created_at = self.created_at.isoformat()

        parent_org_id: None | str | Unset
        if isinstance(self.parent_org_id, Unset):
            parent_org_id = UNSET
        elif isinstance(self.parent_org_id, UUID):
            parent_org_id = str(self.parent_org_id)
        else:
            parent_org_id = self.parent_org_id

        brand_id: None | str | Unset
        if isinstance(self.brand_id, Unset):
            brand_id = UNSET
        else:
            brand_id = self.brand_id

        hidden_menu_sections: list[str] | Unset = UNSET
        if not isinstance(self.hidden_menu_sections, Unset):
            hidden_menu_sections = []
            for hidden_menu_sections_item_data in self.hidden_menu_sections:
                hidden_menu_sections_item = hidden_menu_sections_item_data.value
                hidden_menu_sections.append(hidden_menu_sections_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "type": type_,
                "name": name,
                "default_currency": default_currency,
                "status": status,
                "created_at": created_at,
            }
        )
        if parent_org_id is not UNSET:
            field_dict["parent_org_id"] = parent_org_id
        if brand_id is not UNSET:
            field_dict["brand_id"] = brand_id
        if hidden_menu_sections is not UNSET:
            field_dict["hidden_menu_sections"] = hidden_menu_sections

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        type_ = OrgType(d.pop("type"))

        name = d.pop("name")

        default_currency = d.pop("default_currency")

        status = OrganizationStatus(d.pop("status"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        def _parse_brand_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        brand_id = _parse_brand_id(d.pop("brand_id", UNSET))

        _hidden_menu_sections = d.pop("hidden_menu_sections", UNSET)
        hidden_menu_sections: list[MenuSection] | Unset = UNSET
        if _hidden_menu_sections is not UNSET:
            hidden_menu_sections = []
            for hidden_menu_sections_item_data in _hidden_menu_sections:
                hidden_menu_sections_item = MenuSection(hidden_menu_sections_item_data)

                hidden_menu_sections.append(hidden_menu_sections_item)

        organization = cls(
            id=id,
            type_=type_,
            name=name,
            default_currency=default_currency,
            status=status,
            created_at=created_at,
            parent_org_id=parent_org_id,
            brand_id=brand_id,
            hidden_menu_sections=hidden_menu_sections,
        )

        organization.additional_properties = d
        return organization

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
