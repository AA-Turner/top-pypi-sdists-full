from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.abuse_sender_kind import AbuseSenderKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AbuseSender")


@_attrs_define
class AbuseSender:
    """A sender the abuse-mail ingester recognises. Platform catalogue: no tenant scope, staff-managed, identical for every
    org.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            pattern (str): A full address (`abuse@cloudflare.com`) or a bare domain (`cloudflare.com`). A domain also
                matches its subdomains. Stored normalised (lower-cased, any display-name wrapper and leading `@` removed).
            provider (str): What to record as the report's `provider` when this matches.
            active (bool): Inactive rows stop matching but are kept.
            kind (AbuseSenderKind | Unset): What kind of desk this is.
            default_category (str | Unset): The category recorded when the notice's own words name none (an `AbuseCategory`
                value), or empty to let the content decide.
            reply_address (str | Unset): Where the automated reply goes; empty = the notice's Reply-To, else From.
            manual_reply_step (str | Unset): Non-empty = this desk cannot be answered by mail (no auto-reply is sent); the
                step is listed on the case as left for staff.
            note (str | Unset):
            created_at (datetime.datetime | Unset):
            updated_at (datetime.datetime | Unset):
    """

    id: UUID
    pattern: str
    provider: str
    active: bool
    kind: AbuseSenderKind | Unset = UNSET
    default_category: str | Unset = UNSET
    reply_address: str | Unset = UNSET
    manual_reply_step: str | Unset = UNSET
    note: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        pattern = self.pattern

        provider = self.provider

        active = self.active

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        default_category = self.default_category

        reply_address = self.reply_address

        manual_reply_step = self.manual_reply_step

        note = self.note

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "pattern": pattern,
                "provider": provider,
                "active": active,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if default_category is not UNSET:
            field_dict["default_category"] = default_category
        if reply_address is not UNSET:
            field_dict["reply_address"] = reply_address
        if manual_reply_step is not UNSET:
            field_dict["manual_reply_step"] = manual_reply_step
        if note is not UNSET:
            field_dict["note"] = note
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        pattern = d.pop("pattern")

        provider = d.pop("provider")

        active = d.pop("active")

        _kind = d.pop("kind", UNSET)
        kind: AbuseSenderKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AbuseSenderKind(_kind)

        default_category = d.pop("default_category", UNSET)

        reply_address = d.pop("reply_address", UNSET)

        manual_reply_step = d.pop("manual_reply_step", UNSET)

        note = d.pop("note", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        abuse_sender = cls(
            id=id,
            pattern=pattern,
            provider=provider,
            active=active,
            kind=kind,
            default_category=default_category,
            reply_address=reply_address,
            manual_reply_step=manual_reply_step,
            note=note,
            created_at=created_at,
            updated_at=updated_at,
        )

        abuse_sender.additional_properties = d
        return abuse_sender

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
