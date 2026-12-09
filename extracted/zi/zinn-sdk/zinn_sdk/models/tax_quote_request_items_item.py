from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TaxQuoteRequestItemsItem")


@_attrs_define
class TaxQuoteRequestItemsItem:
    """
    Attributes:
        ref (str): The caller's own handle, echoed back. ⛔ Must be **unique** within the request — the response is
            matched by `ref` rather than by position, so duplicates would collapse and render one price for two products. A
            repeat is a 422 rather than a silent de-duplication.
        kind (str): The `LineKind` value. Together with the ids below it resolves the line's `tax_service_type`, which
            decides **which country** taxes it: an electronically supplied service is taxed where the customer belongs, a
            service a human performs where we belong.
        net_minor (int): The **net** amount, integer minor units (§2.8 — money is never a float). Display only; capped
            at 10^12 minor units (a 422 above it).
        plan_version_id (UUID | Unset):
        listing_package_id (UUID | Unset): `marketplace_package` lines need this or `listing_type_key` (the type decides
            the VAT treatment); with neither the request is refused with a `422`.
        listing_type_key (str | Unset): For a `marketplace_package` line whose package does not exist yet (a guest post
            is created only after Pay): the listing type's key, for example `guest_post`. The engine resolves the type's VAT
            class from it.
        extra_code (str | Unset): REQUIRED when `kind` is `extra` (each extra carries its own VAT classification; the
            bare kind has none); without it the request is refused with a `422`.
    """

    ref: str
    kind: str
    net_minor: int
    plan_version_id: UUID | Unset = UNSET
    listing_package_id: UUID | Unset = UNSET
    listing_type_key: str | Unset = UNSET
    extra_code: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        kind = self.kind

        net_minor = self.net_minor

        plan_version_id: str | Unset = UNSET
        if not isinstance(self.plan_version_id, Unset):
            plan_version_id = str(self.plan_version_id)

        listing_package_id: str | Unset = UNSET
        if not isinstance(self.listing_package_id, Unset):
            listing_package_id = str(self.listing_package_id)

        listing_type_key = self.listing_type_key

        extra_code = self.extra_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
                "kind": kind,
                "net_minor": net_minor,
            }
        )
        if plan_version_id is not UNSET:
            field_dict["plan_version_id"] = plan_version_id
        if listing_package_id is not UNSET:
            field_dict["listing_package_id"] = listing_package_id
        if listing_type_key is not UNSET:
            field_dict["listing_type_key"] = listing_type_key
        if extra_code is not UNSET:
            field_dict["extra_code"] = extra_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref = d.pop("ref")

        kind = d.pop("kind")

        net_minor = d.pop("net_minor")

        _plan_version_id = d.pop("plan_version_id", UNSET)
        plan_version_id: UUID | Unset
        if isinstance(_plan_version_id, Unset):
            plan_version_id = UNSET
        else:
            plan_version_id = UUID(_plan_version_id)

        _listing_package_id = d.pop("listing_package_id", UNSET)
        listing_package_id: UUID | Unset
        if isinstance(_listing_package_id, Unset):
            listing_package_id = UNSET
        else:
            listing_package_id = UUID(_listing_package_id)

        listing_type_key = d.pop("listing_type_key", UNSET)

        extra_code = d.pop("extra_code", UNSET)

        tax_quote_request_items_item = cls(
            ref=ref,
            kind=kind,
            net_minor=net_minor,
            plan_version_id=plan_version_id,
            listing_package_id=listing_package_id,
            listing_type_key=listing_type_key,
            extra_code=extra_code,
        )

        tax_quote_request_items_item.additional_properties = d
        return tax_quote_request_items_item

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
