from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_model_modality import AiModelModality
from ..models.ai_model_status import AiModelStatus
from ..models.ai_provider_code import AiProviderCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiModel")


@_attrs_define
class AiModel:
    """One model, as read from the provider's own catalogue and proven against our prompts. ⛔ Model ids are **data, never a
    hardcoded list** (§2.2) — this table is refreshed daily from each vendor.

        Attributes:
            provider (AiProviderCode): An LLM vendor a customer may bring their own key for. `xai` was added by W24-G on the
                owner's 2026-08-20 instruction naming Grok alongside Claude and ChatGPT.
            model_id (str): Exactly as the provider reports it.
            modality (AiModelModality):
            status (AiModelStatus): `verified` is the only offerable state. `discovered` means the provider lists it and we
                have never proved our prompts run on it — offering one is how a customer's scheduled run fails on a model nobody
                has called.
            supports_tools (bool): Proven by the verification call, not asserted from a catalogue. Every recipe uses a tool
                call, so a model that cannot call tools cannot serve one.
            last_seen_at (datetime.datetime): The last refresh that saw this model in the provider's list. A model that
                stops appearing is marked `withdrawn`; a provider we could not *reach* changes nothing.
            display_name (str | Unset):
            family (str | Unset): The generation family — what a recipe set to "latest" follows. A recipe naming a specific
                `model_id` is never moved by the catalogue (owner ruling 2026-08-20).
            context_window (int | Unset): 0 means the provider did not tell us.
            verified_at (datetime.datetime | None | Unset): When OUR verification last succeeded. ⛔ Not a release date and
                not an ordering key: the nightly job walks the provider's newest-first list in order, so this column ascends
                exactly as release date descends. Ordering by it returns the provider's OLDEST model (D12409).
            released_at (datetime.datetime | None | Unset): The PROVIDER's own release date, read from its models endpoint
                (Anthropic sends `created_at`; OpenAI a unix `created`). This is what "newest" means, and what `GET
                /v1/ai/models` orders by. `null` when the vendor publishes none — such a model sorts LAST, so an unknown date
                never outranks a known one.
    """

    provider: AiProviderCode
    model_id: str
    modality: AiModelModality
    status: AiModelStatus
    supports_tools: bool
    last_seen_at: datetime.datetime
    display_name: str | Unset = UNSET
    family: str | Unset = UNSET
    context_window: int | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    released_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        model_id = self.model_id

        modality = self.modality.value

        status = self.status.value

        supports_tools = self.supports_tools

        last_seen_at = self.last_seen_at.isoformat()

        display_name = self.display_name

        family = self.family

        context_window = self.context_window

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        released_at: None | str | Unset
        if isinstance(self.released_at, Unset):
            released_at = UNSET
        elif isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "model_id": model_id,
                "modality": modality,
                "status": status,
                "supports_tools": supports_tools,
                "last_seen_at": last_seen_at,
            }
        )
        if display_name is not UNSET:
            field_dict["display_name"] = display_name
        if family is not UNSET:
            field_dict["family"] = family
        if context_window is not UNSET:
            field_dict["context_window"] = context_window
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if released_at is not UNSET:
            field_dict["released_at"] = released_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = AiProviderCode(d.pop("provider"))

        model_id = d.pop("model_id")

        modality = AiModelModality(d.pop("modality"))

        status = AiModelStatus(d.pop("status"))

        supports_tools = d.pop("supports_tools")

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        display_name = d.pop("display_name", UNSET)

        family = d.pop("family", UNSET)

        context_window = d.pop("context_window", UNSET)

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

        def _parse_released_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        released_at = _parse_released_at(d.pop("released_at", UNSET))

        ai_model = cls(
            provider=provider,
            model_id=model_id,
            modality=modality,
            status=status,
            supports_tools=supports_tools,
            last_seen_at=last_seen_at,
            display_name=display_name,
            family=family,
            context_window=context_window,
            verified_at=verified_at,
            released_at=released_at,
        )

        ai_model.additional_properties = d
        return ai_model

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
