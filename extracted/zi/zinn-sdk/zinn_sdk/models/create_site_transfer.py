from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateSiteTransfer")


@_attrs_define
class CreateSiteTransfer:
    """
    Attributes:
        target_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        recipient_email (str): Where to notify the recipient, and the record of who the sender meant to send it to.
            **Not** how the receiving organization is resolved — that is `target_org_id`.
        include_domain (bool | Unset): Whether the domain registration, its DNS zone and records, and its mail travel
            with the site. `false` moves the site alone and the receiver points a domain of their own at it. Default: True.
        message (str | Unset): A note shown to the receiver. Never interpreted.
    """

    target_org_id: UUID
    recipient_email: str
    include_domain: bool | Unset = True
    message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target_org_id = str(self.target_org_id)

        recipient_email = self.recipient_email

        include_domain = self.include_domain

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_org_id": target_org_id,
                "recipient_email": recipient_email,
            }
        )
        if include_domain is not UNSET:
            field_dict["include_domain"] = include_domain
        if message is not UNSET:
            field_dict["message"] = message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target_org_id = UUID(d.pop("target_org_id"))

        recipient_email = d.pop("recipient_email")

        include_domain = d.pop("include_domain", UNSET)

        message = d.pop("message", UNSET)

        create_site_transfer = cls(
            target_org_id=target_org_id,
            recipient_email=recipient_email,
            include_domain=include_domain,
            message=message,
        )

        create_site_transfer.additional_properties = d
        return create_site_transfer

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
