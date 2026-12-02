from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_inference_reply_message import AiInferenceReplyMessage
    from ..models.ai_inference_reply_usage import AiInferenceReplyUsage


T = TypeVar("T", bound="AiInferenceReply")


@_attrs_define
class AiInferenceReply:
    """
    Attributes:
        model (str):
        message (AiInferenceReplyMessage):
        finish_reason (str):
        usage (AiInferenceReplyUsage):
        charged_micros (int): What this call charged, in USD micros.
        balance_micros (int): The org's Zinn® AI credit balance after the call, in USD micros.
    """

    model: str
    message: AiInferenceReplyMessage
    finish_reason: str
    usage: AiInferenceReplyUsage
    charged_micros: int
    balance_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        model = self.model

        message = self.message.to_dict()

        finish_reason = self.finish_reason

        usage = self.usage.to_dict()

        charged_micros = self.charged_micros

        balance_micros = self.balance_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "model": model,
                "message": message,
                "finish_reason": finish_reason,
                "usage": usage,
                "charged_micros": charged_micros,
                "balance_micros": balance_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_inference_reply_message import AiInferenceReplyMessage  # noqa: PLC0415
        from ..models.ai_inference_reply_usage import AiInferenceReplyUsage  # noqa: PLC0415

        d = dict(src_dict)
        model = d.pop("model")

        message = AiInferenceReplyMessage.from_dict(d.pop("message"))

        finish_reason = d.pop("finish_reason")

        usage = AiInferenceReplyUsage.from_dict(d.pop("usage"))

        charged_micros = d.pop("charged_micros")

        balance_micros = d.pop("balance_micros")

        ai_inference_reply = cls(
            model=model,
            message=message,
            finish_reason=finish_reason,
            usage=usage,
            charged_micros=charged_micros,
            balance_micros=balance_micros,
        )

        ai_inference_reply.additional_properties = d
        return ai_inference_reply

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
