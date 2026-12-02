from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_image_provider import AiImageProvider
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiImageCredential")


@_attrs_define
class AiImageCredential:
    """A pointer to a customer's own image-provider key. ⛔ There is deliberately no field here that could carry the secret.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        provider (AiImageProvider): An image-generation provider. ⛔ Deliberately a different enum from the text
            `provider` on `AiCredential`: Anthropic publishes no image model and xAI publishes no text model we use, so one
            shared enum would offer every customer at least one combination that can be saved and can never work.
        label (str):
        created_at (datetime.datetime):
        verified_at (datetime.datetime | None | Unset): The last time a **real image generation** on this key succeeded.
            ⛔ `null` means never proven, not broken. Moved only by a generation, never by a cheap auth probe: a probe proves
            the key is accepted and says nothing about whether the account can actually draw anything.
        last_checked_at (datetime.datetime | None | Unset): The last time any check ran, pass or fail. Separate from
            `verified_at` so *"we have not looked recently"* is distinguishable from *"we looked and it failed"*.
        last_check_ok (bool | None | Unset):
        last_check_error (str | Unset): The provider's own words when the last check failed. Empty otherwise.
        broken_since (datetime.datetime | None | Unset): When the key first failed after last passing, or `null` if it
            is not currently broken. ⭐ This is what makes "notify on transition to broken, never per check" possible — a key
            broken for a week produces one message, not seven.
        last_used_at (datetime.datetime | None | Unset):
    """

    id: UUID
    provider: AiImageProvider
    label: str
    created_at: datetime.datetime
    verified_at: datetime.datetime | None | Unset = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    last_check_ok: bool | None | Unset = UNSET
    last_check_error: str | Unset = UNSET
    broken_since: datetime.datetime | None | Unset = UNSET
    last_used_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider = self.provider.value

        label = self.label

        created_at = self.created_at.isoformat()

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_check_ok: bool | None | Unset
        if isinstance(self.last_check_ok, Unset):
            last_check_ok = UNSET
        else:
            last_check_ok = self.last_check_ok

        last_check_error = self.last_check_error

        broken_since: None | str | Unset
        if isinstance(self.broken_since, Unset):
            broken_since = UNSET
        elif isinstance(self.broken_since, datetime.datetime):
            broken_since = self.broken_since.isoformat()
        else:
            broken_since = self.broken_since

        last_used_at: None | str | Unset
        if isinstance(self.last_used_at, Unset):
            last_used_at = UNSET
        elif isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "label": label,
                "created_at": created_at,
            }
        )
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if last_check_ok is not UNSET:
            field_dict["last_check_ok"] = last_check_ok
        if last_check_error is not UNSET:
            field_dict["last_check_error"] = last_check_error
        if broken_since is not UNSET:
            field_dict["broken_since"] = broken_since
        if last_used_at is not UNSET:
            field_dict["last_used_at"] = last_used_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = AiImageProvider(d.pop("provider"))

        label = d.pop("label")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at", UNSET))

        def _parse_last_check_ok(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        last_check_ok = _parse_last_check_ok(d.pop("last_check_ok", UNSET))

        last_check_error = d.pop("last_check_error", UNSET)

        def _parse_broken_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                broken_since_type_0 = datetime.datetime.fromisoformat(data)

                return broken_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        broken_since = _parse_broken_since(d.pop("broken_since", UNSET))

        def _parse_last_used_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at", UNSET))

        ai_image_credential = cls(
            id=id,
            provider=provider,
            label=label,
            created_at=created_at,
            verified_at=verified_at,
            last_checked_at=last_checked_at,
            last_check_ok=last_check_ok,
            last_check_error=last_check_error,
            broken_since=broken_since,
            last_used_at=last_used_at,
        )

        ai_image_credential.additional_properties = d
        return ai_image_credential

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
