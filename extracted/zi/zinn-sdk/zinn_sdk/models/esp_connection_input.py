from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="EspConnectionInput")


@_attrs_define
class EspConnectionInput:
    """⛔ `api_key` is write-only. It is accepted once, written to Vault, and never echoed by any endpoint, log line or
    audit record.

        Attributes:
            api_key (str):
            from_local_part (str | Unset):
            from_display_name (str | Unset):
            sending_domain (str | Unset):
            reply_to (str | Unset):
            org_id (UUID | Unset):
    """

    api_key: str
    from_local_part: str | Unset = UNSET
    from_display_name: str | Unset = UNSET
    sending_domain: str | Unset = UNSET
    reply_to: str | Unset = UNSET
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        api_key = self.api_key

        from_local_part = self.from_local_part

        from_display_name = self.from_display_name

        sending_domain = self.sending_domain

        reply_to = self.reply_to

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "api_key": api_key,
            }
        )
        if from_local_part is not UNSET:
            field_dict["from_local_part"] = from_local_part
        if from_display_name is not UNSET:
            field_dict["from_display_name"] = from_display_name
        if sending_domain is not UNSET:
            field_dict["sending_domain"] = sending_domain
        if reply_to is not UNSET:
            field_dict["reply_to"] = reply_to
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        api_key = d.pop("api_key")

        from_local_part = d.pop("from_local_part", UNSET)

        from_display_name = d.pop("from_display_name", UNSET)

        sending_domain = d.pop("sending_domain", UNSET)

        reply_to = d.pop("reply_to", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        esp_connection_input = cls(
            api_key=api_key,
            from_local_part=from_local_part,
            from_display_name=from_display_name,
            sending_domain=sending_domain,
            reply_to=reply_to,
            org_id=org_id,
        )

        return esp_connection_input
