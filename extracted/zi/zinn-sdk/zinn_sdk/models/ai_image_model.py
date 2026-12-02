from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_image_model_status import AiImageModelStatus
from ..models.ai_image_provider import AiImageProvider
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_image_model_capabilities import AiImageModelCapabilities


T = TypeVar("T", bound="AiImageModel")


@_attrs_define
class AiImageModel:
    """One image model in the catalogue, as the picker renders it.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        provider (AiImageProvider): An image-generation provider. ⛔ Deliberately a different enum from the text
            `provider` on `AiCredential`: Anthropic publishes no image model and xAI publishes no text model we use, so one
            shared enum would offer every customer at least one combination that can be saved and can never work.
        model_id (str): The id sent on the wire — `gpt-image-2`, `gemini-3.1-flash-image`.
        status (AiImageModelStatus):
        display_name (str | Unset): What a customer sees. ⭐ Taken from the provider's own listing where it publishes one
            — Google returns `Nano Banana 2` — so the marketing name arrives from the vendor rather than being hardcoded
            here to rot.
        is_default (bool | Unset): The row a recipe set to "latest" follows. One per provider.
        capabilities (AiImageModelCapabilities | Unset): What one provider will actually honour. ⛔ Every field defaults
            to the conservative answer, so an adapter that forgets to declare something under-promises rather than over-
            promises — a capability table whose default is "yes" lies about the next provider somebody adds.
        price_usd_micros (int | Unset): Per-image price in USD micros. ⛔ Operator-maintained and never written by the
            nightly refresh: no provider publishes a price on its model-listing endpoint, so "keeping it current" from a
            listing would zero every row it touched.
        last_tested_at (datetime.datetime | None | Unset): When a real generation last proved this model works for us.
    """

    id: UUID
    provider: AiImageProvider
    model_id: str
    status: AiImageModelStatus
    display_name: str | Unset = UNSET
    is_default: bool | Unset = UNSET
    capabilities: AiImageModelCapabilities | Unset = UNSET
    price_usd_micros: int | Unset = UNSET
    last_tested_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        provider = self.provider.value

        model_id = self.model_id

        status = self.status.value

        display_name = self.display_name

        is_default = self.is_default

        capabilities: dict[str, Any] | Unset = UNSET
        if not isinstance(self.capabilities, Unset):
            capabilities = self.capabilities.to_dict()

        price_usd_micros = self.price_usd_micros

        last_tested_at: None | str | Unset
        if isinstance(self.last_tested_at, Unset):
            last_tested_at = UNSET
        elif isinstance(self.last_tested_at, datetime.datetime):
            last_tested_at = self.last_tested_at.isoformat()
        else:
            last_tested_at = self.last_tested_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "provider": provider,
                "model_id": model_id,
                "status": status,
            }
        )
        if display_name is not UNSET:
            field_dict["display_name"] = display_name
        if is_default is not UNSET:
            field_dict["is_default"] = is_default
        if capabilities is not UNSET:
            field_dict["capabilities"] = capabilities
        if price_usd_micros is not UNSET:
            field_dict["price_usd_micros"] = price_usd_micros
        if last_tested_at is not UNSET:
            field_dict["last_tested_at"] = last_tested_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_image_model_capabilities import AiImageModelCapabilities  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        provider = AiImageProvider(d.pop("provider"))

        model_id = d.pop("model_id")

        status = AiImageModelStatus(d.pop("status"))

        display_name = d.pop("display_name", UNSET)

        is_default = d.pop("is_default", UNSET)

        _capabilities = d.pop("capabilities", UNSET)
        capabilities: AiImageModelCapabilities | Unset
        if isinstance(_capabilities, Unset):
            capabilities = UNSET
        else:
            capabilities = AiImageModelCapabilities.from_dict(_capabilities)

        price_usd_micros = d.pop("price_usd_micros", UNSET)

        def _parse_last_tested_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_tested_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_tested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_tested_at = _parse_last_tested_at(d.pop("last_tested_at", UNSET))

        ai_image_model = cls(
            id=id,
            provider=provider,
            model_id=model_id,
            status=status,
            display_name=display_name,
            is_default=is_default,
            capabilities=capabilities,
            price_usd_micros=price_usd_micros,
            last_tested_at=last_tested_at,
        )

        ai_image_model.additional_properties = d
        return ai_image_model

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
