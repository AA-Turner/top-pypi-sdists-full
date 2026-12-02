from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_provider_code import AiProviderCode
from ..models.ai_provider_option_key_state import AiProviderOptionKeyState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiProviderOption")


@_attrs_define
class AiProviderOption:
    """One vendor, and whether **this organization** can actually use it. ⚖️ This is the owner's *"tell them which ones"*
    made addressable: a screen can say "this recipe needs an OpenAI key" and link to the paste box, instead of offering
    a provider that will refuse at the first call.

        Attributes:
            provider (AiProviderCode): An LLM vendor a customer may bring their own key for. `xai` was added by W24-G on the
                owner's 2026-08-20 instruction naming Grok alongside Claude and ChatGPT.
            label (str):
            covered_by_credits (bool): Whether Zinn® AI credits can run this vendor. `false` means BYO-only — we hold no
                platform key for it, so a customer on credits must add their own.
            key_state (AiProviderOptionKeyState): The state of THIS organization's key for this vendor.
            verified_model_count (int): How many of this vendor's models we have proven work with our own prompts. ⛔ Zero is
                a real answer and a client must say so, rather than showing an empty picker with no explanation.
            console_url (str | Unset): Where the customer mints a key at that vendor.
            credential_id (None | Unset | UUID):
            last_checked_at (datetime.datetime | None | Unset):
            last_error (str | Unset):
    """

    provider: AiProviderCode
    label: str
    covered_by_credits: bool
    key_state: AiProviderOptionKeyState
    verified_model_count: int
    console_url: str | Unset = UNSET
    credential_id: None | Unset | UUID = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        label = self.label

        covered_by_credits = self.covered_by_credits

        key_state = self.key_state.value

        verified_model_count = self.verified_model_count

        console_url = self.console_url

        credential_id: None | str | Unset
        if isinstance(self.credential_id, Unset):
            credential_id = UNSET
        elif isinstance(self.credential_id, UUID):
            credential_id = str(self.credential_id)
        else:
            credential_id = self.credential_id

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "label": label,
                "covered_by_credits": covered_by_credits,
                "key_state": key_state,
                "verified_model_count": verified_model_count,
            }
        )
        if console_url is not UNSET:
            field_dict["console_url"] = console_url
        if credential_id is not UNSET:
            field_dict["credential_id"] = credential_id
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = AiProviderCode(d.pop("provider"))

        label = d.pop("label")

        covered_by_credits = d.pop("covered_by_credits")

        key_state = AiProviderOptionKeyState(d.pop("key_state"))

        verified_model_count = d.pop("verified_model_count")

        console_url = d.pop("console_url", UNSET)

        def _parse_credential_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                credential_id_type_0 = UUID(data)

                return credential_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        credential_id = _parse_credential_id(d.pop("credential_id", UNSET))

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

        last_error = d.pop("last_error", UNSET)

        ai_provider_option = cls(
            provider=provider,
            label=label,
            covered_by_credits=covered_by_credits,
            key_state=key_state,
            verified_model_count=verified_model_count,
            console_url=console_url,
            credential_id=credential_id,
            last_checked_at=last_checked_at,
            last_error=last_error,
        )

        ai_provider_option.additional_properties = d
        return ai_provider_option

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
