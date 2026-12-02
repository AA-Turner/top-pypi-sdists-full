from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_image_provider import AiImageProvider
from ..models.ai_image_provider_availability_reason import AiImageProviderAvailabilityReason

T = TypeVar("T", bound="AiImageProviderAvailability")


@_attrs_define
class AiImageProviderAvailability:
    """
    Attributes:
        provider (AiImageProvider): An image-generation provider. ⛔ Deliberately a different enum from the text
            `provider` on `AiCredential`: Anthropic publishes no image model and xAI publishes no text model we use, so one
            shared enum would offer every customer at least one combination that can be saved and can never work.
        usable (bool): Whether a generation request naming this provider would succeed. Read the same way the generator
            decides — a key (the customer's own, or the platform's) **and** at least one selectable model.
        reason (AiImageProviderAvailabilityReason): Why not, as a code the client localizes. `no_key` — neither this
            organisation nor the platform holds a usable key. `no_model` — a key exists but nothing in the catalogue has
            been proven to draw. `key_broken` — the organisation's own key failed its last real check and there is no
            platform key behind it.
        model_count (int): How many selectable models this provider has in the catalogue.
        on_customer_key (bool): True when this organisation's own key is what a request would run on. False means
            platform credits — the default route (owner ruling 2026-08-20).
        key_broken (bool): The organisation's own key exists and its last **real generation** check failed. Independent
            of `usable`: with platform credits behind it the provider still works.
    """

    provider: AiImageProvider
    usable: bool
    reason: AiImageProviderAvailabilityReason
    model_count: int
    on_customer_key: bool
    key_broken: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        usable = self.usable

        reason = self.reason.value

        model_count = self.model_count

        on_customer_key = self.on_customer_key

        key_broken = self.key_broken

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "usable": usable,
                "reason": reason,
                "model_count": model_count,
                "on_customer_key": on_customer_key,
                "key_broken": key_broken,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = AiImageProvider(d.pop("provider"))

        usable = d.pop("usable")

        reason = AiImageProviderAvailabilityReason(d.pop("reason"))

        model_count = d.pop("model_count")

        on_customer_key = d.pop("on_customer_key")

        key_broken = d.pop("key_broken")

        ai_image_provider_availability = cls(
            provider=provider,
            usable=usable,
            reason=reason,
            model_count=model_count,
            on_customer_key=on_customer_key,
            key_broken=key_broken,
        )

        ai_image_provider_availability.additional_properties = d
        return ai_image_provider_availability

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
