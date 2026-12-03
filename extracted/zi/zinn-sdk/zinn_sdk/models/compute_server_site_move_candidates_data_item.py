from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerSiteMoveCandidatesDataItem")


@_attrs_define
class ComputeServerSiteMoveCandidatesDataItem:
    """
    Attributes:
        id (UUID):
        primary_domain (str):
        name (str):
        stack_type (str):
        product_line (str): P3-016. `mainstream` or `footprint_free`; both lines can move here.
    """

    id: UUID
    primary_domain: str
    name: str
    stack_type: str
    product_line: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        primary_domain = self.primary_domain

        name = self.name

        stack_type = self.stack_type

        product_line = self.product_line

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "primary_domain": primary_domain,
                "name": name,
                "stack_type": stack_type,
                "product_line": product_line,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        primary_domain = d.pop("primary_domain")

        name = d.pop("name")

        stack_type = d.pop("stack_type")

        product_line = d.pop("product_line")

        compute_server_site_move_candidates_data_item = cls(
            id=id,
            primary_domain=primary_domain,
            name=name,
            stack_type=stack_type,
            product_line=product_line,
        )

        compute_server_site_move_candidates_data_item.additional_properties = d
        return compute_server_site_move_candidates_data_item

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
