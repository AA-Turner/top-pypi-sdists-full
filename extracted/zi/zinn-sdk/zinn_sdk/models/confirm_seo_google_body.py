from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.confirm_seo_google_body_answer import ConfirmSeoGoogleBodyAnswer

T = TypeVar("T", bound="ConfirmSeoGoogleBody")


@_attrs_define
class ConfirmSeoGoogleBody:
    """
    Attributes:
        ticket (str):
        answer (ConfirmSeoGoogleBodyAnswer):
    """

    ticket: str
    answer: ConfirmSeoGoogleBodyAnswer
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ticket = self.ticket

        answer = self.answer.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ticket": ticket,
                "answer": answer,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ticket = d.pop("ticket")

        answer = ConfirmSeoGoogleBodyAnswer(d.pop("answer"))

        confirm_seo_google_body = cls(
            ticket=ticket,
            answer=answer,
        )

        confirm_seo_google_body.additional_properties = d
        return confirm_seo_google_body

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
