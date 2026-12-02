from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_credential_state import AiCredentialState
from ..models.ai_provider_code import AiProviderCode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AiCredential")


@_attrs_define
class AiCredential:
    """A pointer to a customer's own provider key. ⛔ There is deliberately no field here that could carry the secret.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        provider (AiProviderCode): An LLM vendor a customer may bring their own key for. `xai` was added by W24-G on the
            owner's 2026-08-20 instruction naming Grok alongside Claude and ChatGPT.
        label (str):
        created_at (datetime.datetime):
        state (AiCredentialState | Unset): Whether the key is known to work. ⛔ Three values, not two: "we have never
            tried it" and "we tried it and it failed" must not collapse, because telling a customer their valid key is
            broken is worse than saying nothing.
        last_checked_at (datetime.datetime | None | Unset): When we last *asked*, whatever the answer — distinct from
            `verified_at`, which is when it last *worked*. A key checked five minutes ago and broken has a recent
            `last_checked_at` and a stale `verified_at`.
        broken_since (datetime.datetime | None | Unset):
        tested_on_save (bool | Unset): Only on the response to `addAiCredential`. Whether the on-save test actually
            **ran** — ⛔ not whether it passed. `false` means we could not even try, which is `untested` and not `broken`; a
            screen showing them the same would tell a customer with a good key that it had failed.
        last_error (str | Unset): The provider's own reason, trimmed, for the customer to act on. "Your credit balance
            is too low" needs a different response from "this key was revoked".
        failure (None | Unset | VendorFailure): What the customer is told about the last failure, and where they may be
            sent (CLAUDE.md §57). `null` when the key works or has never been tried — ⛔ which is not the same as "fine", and
            the screen must keep `state`'s three-way distinction rather than reading a null here as healthy. It sits beside
            `last_error` rather than replacing it: the vendor's own words are what a support engineer needs, and the class
            plus the link are what the customer needs.
        verified_at (datetime.datetime | None | Unset): The last time a real call on this key succeeded. ⛔ `null` means
            **never proven**, not broken — telling a customer their valid key is invalid is worse than saying nothing.
        last_used_at (datetime.datetime | None | Unset):
    """

    id: UUID
    provider: AiProviderCode
    label: str
    created_at: datetime.datetime
    state: AiCredentialState | Unset = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    broken_since: datetime.datetime | None | Unset = UNSET
    tested_on_save: bool | Unset = UNSET
    last_error: str | Unset = UNSET
    failure: None | Unset | VendorFailure = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    last_used_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        id = str(self.id)

        provider = self.provider.value

        label = self.label

        created_at = self.created_at.isoformat()

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        broken_since: None | str | Unset
        if isinstance(self.broken_since, Unset):
            broken_since = UNSET
        elif isinstance(self.broken_since, datetime.datetime):
            broken_since = self.broken_since.isoformat()
        else:
            broken_since = self.broken_since

        tested_on_save = self.tested_on_save

        last_error = self.last_error

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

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
        if state is not UNSET:
            field_dict["state"] = state
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if broken_since is not UNSET:
            field_dict["broken_since"] = broken_since
        if tested_on_save is not UNSET:
            field_dict["tested_on_save"] = tested_on_save
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if failure is not UNSET:
            field_dict["failure"] = failure
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if last_used_at is not UNSET:
            field_dict["last_used_at"] = last_used_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = AiProviderCode(d.pop("provider"))

        label = d.pop("label")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        _state = d.pop("state", UNSET)
        state: AiCredentialState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = AiCredentialState(_state)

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

        tested_on_save = d.pop("tested_on_save", UNSET)

        last_error = d.pop("last_error", UNSET)

        def _parse_failure(data: object) -> None | Unset | VendorFailure:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = VendorFailure.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VendorFailure, data)

        failure = _parse_failure(d.pop("failure", UNSET))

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

        ai_credential = cls(
            id=id,
            provider=provider,
            label=label,
            created_at=created_at,
            state=state,
            last_checked_at=last_checked_at,
            broken_since=broken_since,
            tested_on_save=tested_on_save,
            last_error=last_error,
            failure=failure,
            verified_at=verified_at,
            last_used_at=last_used_at,
        )

        ai_credential.additional_properties = d
        return ai_credential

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
