from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_invoice_block_kind import AgencyInvoiceBlockKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoiceBlock")


@_attrs_define
class AgencyInvoiceBlock:
    """A reusable free-text block an agency saves once and reuses.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        kind (AgencyInvoiceBlockKind):
        body (str | Unset):
        is_default (bool | Unset):
    """

    id: UUID
    name: str
    kind: AgencyInvoiceBlockKind
    body: str | Unset = UNSET
    is_default: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        kind = self.kind.value

        body = self.body

        is_default = self.is_default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "kind": kind,
            }
        )
        if body is not UNSET:
            field_dict["body"] = body
        if is_default is not UNSET:
            field_dict["is_default"] = is_default

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        kind = AgencyInvoiceBlockKind(d.pop("kind"))

        body = d.pop("body", UNSET)

        is_default = d.pop("is_default", UNSET)

        agency_invoice_block = cls(
            id=id,
            name=name,
            kind=kind,
            body=body,
            is_default=is_default,
        )

        agency_invoice_block.additional_properties = d
        return agency_invoice_block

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
