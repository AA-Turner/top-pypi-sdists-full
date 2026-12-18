from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingAiDraft")


@_attrs_define
class EmailMarketingAiDraft:
    """
    Attributes:
        subject_a (str):
        subject_b (str): A second subject line for an A/B test.
        preheader (str):
        html (str): The body, sanitised to p, h2, h3, lists, links, strong, em and br.
        model (str):
    """

    subject_a: str
    subject_b: str
    preheader: str
    html: str
    model: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject_a = self.subject_a

        subject_b = self.subject_b

        preheader = self.preheader

        html = self.html

        model = self.model

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject_a": subject_a,
                "subject_b": subject_b,
                "preheader": preheader,
                "html": html,
                "model": model,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subject_a = d.pop("subject_a")

        subject_b = d.pop("subject_b")

        preheader = d.pop("preheader")

        html = d.pop("html")

        model = d.pop("model")

        email_marketing_ai_draft = cls(
            subject_a=subject_a,
            subject_b=subject_b,
            preheader=preheader,
            html=html,
            model=model,
        )

        email_marketing_ai_draft.additional_properties = d
        return email_marketing_ai_draft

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
