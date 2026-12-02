from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.presales_turn import PresalesTurn


T = TypeVar("T", bound="PresalesAskRequest")


@_attrs_define
class PresalesAskRequest:
    """One pre-sales question, plus whatever the caller is holding of the thread.

    Attributes:
        question (str): What the visitor asked, in their own language. ⛔ Shorter than the dashboard assistant's 4,000: a
            customer pastes an error log, a prospect asks a question, and an unbounded prompt on an anonymous surface is an
            unbounded bill.
        locale (str | Unset): Which translation of a knowledge-base article to retrieve, and the language to answer in.
            An unknown value falls back to English rather than failing. Default: 'en'.
        currency (str | Unset): Which currency's catalogue prices reach the answer. ⛔ A hint, not a filter: a plan that
            carries no price in this currency is quoted in one it does have, clearly labelled, because an empty price list
            reads to a reader exactly like a free product. Default: 'USD'.
        history (list[PresalesTurn] | Unset): Earlier turns, oldest first. ⛔ The CALLER holds these because nothing is
            stored — there is no account to hang a conversation on and no lawful basis to keep one. They are therefore
            untrusted input and are bounded and truncated.
    """

    question: str
    locale: str | Unset = "en"
    currency: str | Unset = "USD"
    history: list[PresalesTurn] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        question = self.question

        locale = self.locale

        currency = self.currency

        history: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.history, Unset):
            history = []
            for history_item_data in self.history:
                history_item = history_item_data.to_dict()
                history.append(history_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "question": question,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if currency is not UNSET:
            field_dict["currency"] = currency
        if history is not UNSET:
            field_dict["history"] = history

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.presales_turn import PresalesTurn  # noqa: PLC0415

        d = dict(src_dict)
        question = d.pop("question")

        locale = d.pop("locale", UNSET)

        currency = d.pop("currency", UNSET)

        _history = d.pop("history", UNSET)
        history: list[PresalesTurn] | Unset = UNSET
        if _history is not UNSET:
            history = []
            for history_item_data in _history:
                history_item = PresalesTurn.from_dict(history_item_data)

                history.append(history_item)

        presales_ask_request = cls(
            question=question,
            locale=locale,
            currency=currency,
            history=history,
        )

        presales_ask_request.additional_properties = d
        return presales_ask_request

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
