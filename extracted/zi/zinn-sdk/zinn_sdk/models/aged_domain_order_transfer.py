from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgedDomainOrderTransfer")


@_attrs_define
class AgedDomainOrderTransfer:
    """AGEDORDER r3 (owner 2026-12-14): the transfer code (EPP/auth code) the supplier gave us for this domain.
    `code_ready` means staff entered it (kept in Vault, never in this payload). For `destination.kind: code` the buyer
    reads it with `POST /v1/marketplace/aged-domain-orders/{id}/transfer-code`; for `zinn` staff use it to move the
    domain into the buyer's Zinn® account. AGEDORDER r6: saving the code on a `zinn` order starts the transfer-in
    automatically; it is delivered when the transfer completes and the buyer's owner details are on the domain (a
    failure is held for staff, never refunded).

        Attributes:
            code_ready (bool | Unset):
            code_received_at (datetime.datetime | None | Unset):
    """

    code_ready: bool | Unset = UNSET
    code_received_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code_ready = self.code_ready

        code_received_at: None | str | Unset
        if isinstance(self.code_received_at, Unset):
            code_received_at = UNSET
        elif isinstance(self.code_received_at, datetime.datetime):
            code_received_at = self.code_received_at.isoformat()
        else:
            code_received_at = self.code_received_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if code_ready is not UNSET:
            field_dict["code_ready"] = code_ready
        if code_received_at is not UNSET:
            field_dict["code_received_at"] = code_received_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code_ready = d.pop("code_ready", UNSET)

        def _parse_code_received_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                code_received_at_type_0 = datetime.datetime.fromisoformat(data)

                return code_received_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        code_received_at = _parse_code_received_at(d.pop("code_received_at", UNSET))

        aged_domain_order_transfer = cls(
            code_ready=code_ready,
            code_received_at=code_received_at,
        )

        aged_domain_order_transfer.additional_properties = d
        return aged_domain_order_transfer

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
