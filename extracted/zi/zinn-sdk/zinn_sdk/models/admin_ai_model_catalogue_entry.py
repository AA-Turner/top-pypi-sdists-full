from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_ai_model_catalogue_entry_modality import AdminAiModelCatalogueEntryModality
from ..models.admin_ai_model_catalogue_entry_status import AdminAiModelCatalogueEntryStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminAiModelCatalogueEntry")


@_attrs_define
class AdminAiModelCatalogueEntry:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        provider (str): Catalogue provider id (openai, anthropic, gemini, xai, mistral, deepseek, openrouter).
        model_id (str):
        label (str):
        family (str): The series key the keep-newest-two rule groups by.
        modality (AdminAiModelCatalogueEntryModality):
        status (AdminAiModelCatalogueEntryStatus):
        capabilities (list[str]):
        released (datetime.date | None | Unset):
        status_reason (str | Unset): family, aged, deprecated, withdrawn or unpriced.
        successor (str | Unset): The model a saved choice moves to. Empty while current.
        context_window (int | Unset):
        max_output_tokens (int | Unset):
        input_usd_per_mtok (None | str | Unset): Exact decimal
        output_usd_per_mtok (None | str | Unset): Exact decimal
        image_usd_micros (int | None | Unset): Image models
        price_source (str | Unset):
        price_captured_on (datetime.date | None | Unset):
        listed_by (str | Unset):
        first_seen_at (datetime.datetime | None | Unset):
        status_changed_at (datetime.datetime | None | Unset):
    """

    id: UUID
    provider: str
    model_id: str
    label: str
    family: str
    modality: AdminAiModelCatalogueEntryModality
    status: AdminAiModelCatalogueEntryStatus
    capabilities: list[str]
    released: datetime.date | None | Unset = UNSET
    status_reason: str | Unset = UNSET
    successor: str | Unset = UNSET
    context_window: int | Unset = UNSET
    max_output_tokens: int | Unset = UNSET
    input_usd_per_mtok: None | str | Unset = UNSET
    output_usd_per_mtok: None | str | Unset = UNSET
    image_usd_micros: int | None | Unset = UNSET
    price_source: str | Unset = UNSET
    price_captured_on: datetime.date | None | Unset = UNSET
    listed_by: str | Unset = UNSET
    first_seen_at: datetime.datetime | None | Unset = UNSET
    status_changed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider = self.provider

        model_id = self.model_id

        label = self.label

        family = self.family

        modality = self.modality.value

        status = self.status.value

        capabilities = self.capabilities

        released: None | str | Unset
        if isinstance(self.released, Unset):
            released = UNSET
        elif isinstance(self.released, datetime.date):
            released = self.released.isoformat()
        else:
            released = self.released

        status_reason = self.status_reason

        successor = self.successor

        context_window = self.context_window

        max_output_tokens = self.max_output_tokens

        input_usd_per_mtok: None | str | Unset
        if isinstance(self.input_usd_per_mtok, Unset):
            input_usd_per_mtok = UNSET
        else:
            input_usd_per_mtok = self.input_usd_per_mtok

        output_usd_per_mtok: None | str | Unset
        if isinstance(self.output_usd_per_mtok, Unset):
            output_usd_per_mtok = UNSET
        else:
            output_usd_per_mtok = self.output_usd_per_mtok

        image_usd_micros: int | None | Unset
        if isinstance(self.image_usd_micros, Unset):
            image_usd_micros = UNSET
        else:
            image_usd_micros = self.image_usd_micros

        price_source = self.price_source

        price_captured_on: None | str | Unset
        if isinstance(self.price_captured_on, Unset):
            price_captured_on = UNSET
        elif isinstance(self.price_captured_on, datetime.date):
            price_captured_on = self.price_captured_on.isoformat()
        else:
            price_captured_on = self.price_captured_on

        listed_by = self.listed_by

        first_seen_at: None | str | Unset
        if isinstance(self.first_seen_at, Unset):
            first_seen_at = UNSET
        elif isinstance(self.first_seen_at, datetime.datetime):
            first_seen_at = self.first_seen_at.isoformat()
        else:
            first_seen_at = self.first_seen_at

        status_changed_at: None | str | Unset
        if isinstance(self.status_changed_at, Unset):
            status_changed_at = UNSET
        elif isinstance(self.status_changed_at, datetime.datetime):
            status_changed_at = self.status_changed_at.isoformat()
        else:
            status_changed_at = self.status_changed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "model_id": model_id,
                "label": label,
                "family": family,
                "modality": modality,
                "status": status,
                "capabilities": capabilities,
            }
        )
        if released is not UNSET:
            field_dict["released"] = released
        if status_reason is not UNSET:
            field_dict["status_reason"] = status_reason
        if successor is not UNSET:
            field_dict["successor"] = successor
        if context_window is not UNSET:
            field_dict["context_window"] = context_window
        if max_output_tokens is not UNSET:
            field_dict["max_output_tokens"] = max_output_tokens
        if input_usd_per_mtok is not UNSET:
            field_dict["input_usd_per_mtok"] = input_usd_per_mtok
        if output_usd_per_mtok is not UNSET:
            field_dict["output_usd_per_mtok"] = output_usd_per_mtok
        if image_usd_micros is not UNSET:
            field_dict["image_usd_micros"] = image_usd_micros
        if price_source is not UNSET:
            field_dict["price_source"] = price_source
        if price_captured_on is not UNSET:
            field_dict["price_captured_on"] = price_captured_on
        if listed_by is not UNSET:
            field_dict["listed_by"] = listed_by
        if first_seen_at is not UNSET:
            field_dict["first_seen_at"] = first_seen_at
        if status_changed_at is not UNSET:
            field_dict["status_changed_at"] = status_changed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = d.pop("provider")

        model_id = d.pop("model_id")

        label = d.pop("label")

        family = d.pop("family")

        modality = AdminAiModelCatalogueEntryModality(d.pop("modality"))

        status = AdminAiModelCatalogueEntryStatus(d.pop("status"))

        capabilities = cast(list[str], d.pop("capabilities"))

        def _parse_released(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_type_0 = datetime.date.fromisoformat(data)

                return released_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        released = _parse_released(d.pop("released", UNSET))

        status_reason = d.pop("status_reason", UNSET)

        successor = d.pop("successor", UNSET)

        context_window = d.pop("context_window", UNSET)

        max_output_tokens = d.pop("max_output_tokens", UNSET)

        def _parse_input_usd_per_mtok(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        input_usd_per_mtok = _parse_input_usd_per_mtok(d.pop("input_usd_per_mtok", UNSET))

        def _parse_output_usd_per_mtok(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        output_usd_per_mtok = _parse_output_usd_per_mtok(d.pop("output_usd_per_mtok", UNSET))

        def _parse_image_usd_micros(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        image_usd_micros = _parse_image_usd_micros(d.pop("image_usd_micros", UNSET))

        price_source = d.pop("price_source", UNSET)

        def _parse_price_captured_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                price_captured_on_type_0 = datetime.date.fromisoformat(data)

                return price_captured_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        price_captured_on = _parse_price_captured_on(d.pop("price_captured_on", UNSET))

        listed_by = d.pop("listed_by", UNSET)

        def _parse_first_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_seen_at = _parse_first_seen_at(d.pop("first_seen_at", UNSET))

        def _parse_status_changed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return status_changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        status_changed_at = _parse_status_changed_at(d.pop("status_changed_at", UNSET))

        admin_ai_model_catalogue_entry = cls(
            id=id,
            provider=provider,
            model_id=model_id,
            label=label,
            family=family,
            modality=modality,
            status=status,
            capabilities=capabilities,
            released=released,
            status_reason=status_reason,
            successor=successor,
            context_window=context_window,
            max_output_tokens=max_output_tokens,
            input_usd_per_mtok=input_usd_per_mtok,
            output_usd_per_mtok=output_usd_per_mtok,
            image_usd_micros=image_usd_micros,
            price_source=price_source,
            price_captured_on=price_captured_on,
            listed_by=listed_by,
            first_seen_at=first_seen_at,
            status_changed_at=status_changed_at,
        )

        admin_ai_model_catalogue_entry.additional_properties = d
        return admin_ai_model_catalogue_entry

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
