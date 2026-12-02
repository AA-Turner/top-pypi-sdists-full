from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_order_update_input_kind import StoreOrderUpdateInputKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="StoreOrderUpdateInput")


@_attrs_define
class StoreOrderUpdateInput:
    """
    Attributes:
        kind (StoreOrderUpdateInputKind):
        request_id (str): Idempotency key per order, across every `kind`: a reused id returns the first update and books
            nothing.
        tracking_url (str | Unset): An absolute https URL whose host is a public DNS name (not percent-encoded, not an
            IP literal, loopback or bare name; punycode allowed), a numeric port 1-65535 if any, no userinfo, no space,
            separator or control character of any script (422 `urlInvalid` otherwise); replaces the order's tracking link
            for a `shipped` update.
    """

    kind: StoreOrderUpdateInputKind
    request_id: str
    tracking_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        request_id = self.request_id

        tracking_url = self.tracking_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "request_id": request_id,
            }
        )
        if tracking_url is not UNSET:
            field_dict["tracking_url"] = tracking_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = StoreOrderUpdateInputKind(d.pop("kind"))

        request_id = d.pop("request_id")

        tracking_url = d.pop("tracking_url", UNSET)

        store_order_update_input = cls(
            kind=kind,
            request_id=request_id,
            tracking_url=tracking_url,
        )

        store_order_update_input.additional_properties = d
        return store_order_update_input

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
