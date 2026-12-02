from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LicenceSeatCreate")


@_attrs_define
class LicenceSeatCreate:
    """⛔ **No `serial` field, deliberately.** The value belongs in Vault at `vault_ref`; accepting it here would put a
    credential in a request body, an audit row and a browser's memory at once.

        Attributes:
            label (str):
            vault_ref (str | Unset):
            tier (str | Unset):
            expires_at (datetime.datetime | None | Unset):
            notes (str | Unset):
    """

    label: str
    vault_ref: str | Unset = UNSET
    tier: str | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        vault_ref = self.vault_ref

        tier = self.tier

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
            }
        )
        if vault_ref is not UNSET:
            field_dict["vault_ref"] = vault_ref
        if tier is not UNSET:
            field_dict["tier"] = tier
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        vault_ref = d.pop("vault_ref", UNSET)

        tier = d.pop("tier", UNSET)

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        notes = d.pop("notes", UNSET)

        licence_seat_create = cls(
            label=label,
            vault_ref=vault_ref,
            tier=tier,
            expires_at=expires_at,
            notes=notes,
        )

        licence_seat_create.additional_properties = d
        return licence_seat_create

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
