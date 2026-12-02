from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_agent_answer_refusal import ChatAgentAnswerRefusal
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chat_agent_answer_citations_item import ChatAgentAnswerCitationsItem
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="ChatAgentAnswer")


@_attrs_define
class ChatAgentAnswer:
    """
    Attributes:
        conversation_id (UUID):
        reply (str):
        citations (list[ChatAgentAnswerCitationsItem]): The pages of this site the answer was drawn from.
        handoff_suggested (bool): ⛔ **Not an error.** `true` means the agent could not answer from this site's content
            and a person should take over. Rendering it as a fault would blame a vendor outage for an honest gap in the
            index.
        refusal (ChatAgentAnswerRefusal | Unset): Present only when the turn was refused rather than answered. `refused`
            is a deliberate decline of ours (a monthly cap reached, an agent switched off) and names no vendor;
            `unavailable` is our own fault and also names none. ⛔ On the public widget endpoint every refusal carries the
            same neutral `reply` — a visitor holds no key and pays no bill, so a key or credit instruction is never
            addressed to them (D25020).
        failure (None | Unset | VendorFailure): The classified §2.57 failure behind a refusal — which vendor, whose key,
            which door. ⛔ Returned ONLY by the owner's preview endpoint; the public widget endpoint never carries it,
            because it names the vendor.
    """

    conversation_id: UUID
    reply: str
    citations: list[ChatAgentAnswerCitationsItem]
    handoff_suggested: bool
    refusal: ChatAgentAnswerRefusal | Unset = UNSET
    failure: None | Unset | VendorFailure = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        conversation_id = str(self.conversation_id)

        reply = self.reply

        citations = []
        for citations_item_data in self.citations:
            citations_item = citations_item_data.to_dict()
            citations.append(citations_item)

        handoff_suggested = self.handoff_suggested

        refusal: str | Unset = UNSET
        if not isinstance(self.refusal, Unset):
            refusal = self.refusal.value

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "conversation_id": conversation_id,
                "reply": reply,
                "citations": citations,
                "handoff_suggested": handoff_suggested,
            }
        )
        if refusal is not UNSET:
            field_dict["refusal"] = refusal
        if failure is not UNSET:
            field_dict["failure"] = failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_agent_answer_citations_item import ChatAgentAnswerCitationsItem  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        conversation_id = UUID(d.pop("conversation_id"))

        reply = d.pop("reply")

        citations = []
        _citations = d.pop("citations")
        for citations_item_data in _citations:
            citations_item = ChatAgentAnswerCitationsItem.from_dict(citations_item_data)

            citations.append(citations_item)

        handoff_suggested = d.pop("handoff_suggested")

        _refusal = d.pop("refusal", UNSET)
        refusal: ChatAgentAnswerRefusal | Unset
        if isinstance(_refusal, Unset):
            refusal = UNSET
        else:
            refusal = ChatAgentAnswerRefusal(_refusal)

        def _parse_failure(data: object) -> None | Unset | VendorFailure:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_1 = VendorFailure.from_dict(data)

                return failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VendorFailure, data)

        failure = _parse_failure(d.pop("failure", UNSET))

        chat_agent_answer = cls(
            conversation_id=conversation_id,
            reply=reply,
            citations=citations,
            handoff_suggested=handoff_suggested,
            refusal=refusal,
            failure=failure,
        )

        chat_agent_answer.additional_properties = d
        return chat_agent_answer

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
