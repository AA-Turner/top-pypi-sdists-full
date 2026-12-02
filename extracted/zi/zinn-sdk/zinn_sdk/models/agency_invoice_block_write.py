from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.agency_invoice_block_write_kind import AgencyInvoiceBlockWriteKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoiceBlockWrite")


@_attrs_define
class AgencyInvoiceBlockWrite:
    """
    Attributes:
        name (str | Unset):
        kind (AgencyInvoiceBlockWriteKind | Unset):
        body (str | Unset):
        is_default (bool | Unset):
    """

    name: str | Unset = UNSET
    kind: AgencyInvoiceBlockWriteKind | Unset = UNSET
    body: str | Unset = UNSET
    is_default: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        body = self.body

        is_default = self.is_default

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if kind is not UNSET:
            field_dict["kind"] = kind
        if body is not UNSET:
            field_dict["body"] = body
        if is_default is not UNSET:
            field_dict["is_default"] = is_default

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: AgencyInvoiceBlockWriteKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AgencyInvoiceBlockWriteKind(_kind)

        body = d.pop("body", UNSET)

        is_default = d.pop("is_default", UNSET)

        agency_invoice_block_write = cls(
            name=name,
            kind=kind,
            body=body,
            is_default=is_default,
        )

        return agency_invoice_block_write
