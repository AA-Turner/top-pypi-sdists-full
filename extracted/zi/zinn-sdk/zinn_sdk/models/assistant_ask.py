from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AssistantAsk")


@_attrs_define
class AssistantAsk:
    """
    Attributes:
        question (str): The customer's question, in their own language. Longer than this is a paste, not a question, and
            an unbounded prompt is an unbounded bill — so it is a `422`.
        site_id (None | Unset | UUID): Which of your sites this is about. ⛔ Validated against your own sites before
            anything is read — an id from a client is a request, not a fact.
        page_context (str | Unset): The screen you asked from, as a route path — e.g. `/sites/{siteId}/backups`. "Why is
            this failing?" asked on the backups screen and on the DNS screen are different questions, and this is what tells
            the assistant which one you meant.

            ⛔ **A hint, and it is given to the model as a hint.** It can never widen what the answer is allowed to read —
            only `site_id` decides that, and only `site_id` is validated against your own sites. The worst a forged value
            can do is make an answer about the wrong screen for whoever forged it.
    """

    question: str
    site_id: None | Unset | UUID = UNSET
    page_context: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        question = self.question

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        page_context = self.page_context

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "question": question,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if page_context is not UNSET:
            field_dict["page_context"] = page_context

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        question = d.pop("question")

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_1 = UUID(data)

                return site_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        page_context = d.pop("page_context", UNSET)

        assistant_ask = cls(
            question=question,
            site_id=site_id,
            page_context=page_context,
        )

        assistant_ask.additional_properties = d
        return assistant_ask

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
