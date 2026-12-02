from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_inference_message import AiInferenceMessage


T = TypeVar("T", bound="AiInferenceChatRequest")


@_attrs_define
class AiInferenceChatRequest:
    """
    Attributes:
        messages (list[AiInferenceMessage]):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        model (str | Unset): A model from `GET /v1/ai/inference/models`; empty means the default.
        max_output_tokens (int | Unset):  Default: 2048.
        reasoning (bool | Unset): Let a reasoning model think before it answers. Off by default, because the thinking is
            output tokens: opted in, it counts against `max_output_tokens` and is billed like the answer. Models that do not
            reason ignore it. Default: False.
    """

    messages: list[AiInferenceMessage]
    org_id: UUID | Unset = UNSET
    model: str | Unset = UNSET
    max_output_tokens: int | Unset = 2048
    reasoning: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        model = self.model

        max_output_tokens = self.max_output_tokens

        reasoning = self.reasoning

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "messages": messages,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if model is not UNSET:
            field_dict["model"] = model
        if max_output_tokens is not UNSET:
            field_dict["max_output_tokens"] = max_output_tokens
        if reasoning is not UNSET:
            field_dict["reasoning"] = reasoning

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_inference_message import AiInferenceMessage  # noqa: PLC0415

        d = dict(src_dict)
        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = AiInferenceMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        model = d.pop("model", UNSET)

        max_output_tokens = d.pop("max_output_tokens", UNSET)

        reasoning = d.pop("reasoning", UNSET)

        ai_inference_chat_request = cls(
            messages=messages,
            org_id=org_id,
            model=model,
            max_output_tokens=max_output_tokens,
            reasoning=reasoning,
        )

        ai_inference_chat_request.additional_properties = d
        return ai_inference_chat_request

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
