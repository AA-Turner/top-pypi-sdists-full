from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerOrderDomain")


@_attrs_define
class PartnerOrderDomain:
    """
    Attributes:
        domain_id (UUID):
        status (str):
        nameservers (list[str]):
        expires_at (datetime.datetime | None):
        transfer_sent_at (datetime.datetime | None | Unset): While a transfer-in is open (`ownership_mode` =
            `transferring_in`), when the registrar accepted the transfer request, so you can show your customer "with the
            registrar since" a date. Rewritten when a retry sends a new request. Null on every other domain, and on a
            transfer sent before this was recorded.
    """

    domain_id: UUID
    status: str
    nameservers: list[str]
    expires_at: datetime.datetime | None
    transfer_sent_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        status = self.status

        nameservers = self.nameservers

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        transfer_sent_at: None | str | Unset
        if isinstance(self.transfer_sent_at, Unset):
            transfer_sent_at = UNSET
        elif isinstance(self.transfer_sent_at, datetime.datetime):
            transfer_sent_at = self.transfer_sent_at.isoformat()
        else:
            transfer_sent_at = self.transfer_sent_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "status": status,
                "nameservers": nameservers,
                "expires_at": expires_at,
            }
        )
        if transfer_sent_at is not UNSET:
            field_dict["transfer_sent_at"] = transfer_sent_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        status = d.pop("status")

        nameservers = cast(list[str], d.pop("nameservers"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        def _parse_transfer_sent_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transfer_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return transfer_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        transfer_sent_at = _parse_transfer_sent_at(d.pop("transfer_sent_at", UNSET))

        partner_order_domain = cls(
            domain_id=domain_id,
            status=status,
            nameservers=nameservers,
            expires_at=expires_at,
            transfer_sent_at=transfer_sent_at,
        )

        partner_order_domain.additional_properties = d
        return partner_order_domain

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
