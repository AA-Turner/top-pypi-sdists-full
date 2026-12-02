from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_image_provider import AiImageProvider
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiImageCredentialCreate")


@_attrs_define
class AiImageCredentialCreate:
    """
    Attributes:
        provider (AiImageProvider): An image-generation provider. ⛔ Deliberately a different enum from the text
            `provider` on `AiCredential`: Anthropic publishes no image model and xAI publishes no text model we use, so one
            shared enum would offer every customer at least one combination that can be saved and can never work.
        api_key (str): The key itself. Written straight to Vault and never returned.
        label (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    provider: AiImageProvider
    api_key: str
    label: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        api_key = self.api_key

        label = self.label

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "api_key": api_key,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = AiImageProvider(d.pop("provider"))

        api_key = d.pop("api_key")

        label = d.pop("label", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        ai_image_credential_create = cls(
            provider=provider,
            api_key=api_key,
            label=label,
            org_id=org_id,
        )

        ai_image_credential_create.additional_properties = d
        return ai_image_credential_create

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
