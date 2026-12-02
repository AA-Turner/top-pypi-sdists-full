from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TranslationString")


@_attrs_define
class TranslationString:
    """
    Attributes:
        id (UUID): The translation row — what `reportWrongTranslation` addresses.
        field (str):
        surface (str):
        source_text (str): The English this was translated from.
        text (str): What we publish in this locale. Empty when nothing is published yet.
        status (str):  Example: up_to_date.
        human_review_reason (str): Empty unless the row is already in the human queue.
        stale (bool): Whether the published text was translated from the English shown beside it. A stale row renders a
            translation of copy that has since changed, and a reviewer comparing the two without knowing that would report a
            perfectly good translation of a sentence we no longer use.
    """

    id: UUID
    field: str
    surface: str
    source_text: str
    text: str
    status: str
    human_review_reason: str
    stale: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        field = self.field

        surface = self.surface

        source_text = self.source_text

        text = self.text

        status = self.status

        human_review_reason = self.human_review_reason

        stale = self.stale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "field": field,
                "surface": surface,
                "source_text": source_text,
                "text": text,
                "status": status,
                "human_review_reason": human_review_reason,
                "stale": stale,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        field = d.pop("field")

        surface = d.pop("surface")

        source_text = d.pop("source_text")

        text = d.pop("text")

        status = d.pop("status")

        human_review_reason = d.pop("human_review_reason")

        stale = d.pop("stale")

        translation_string = cls(
            id=id,
            field=field,
            surface=surface,
            source_text=source_text,
            text=text,
            status=status,
            human_review_reason=human_review_reason,
            stale=stale,
        )

        translation_string.additional_properties = d
        return translation_string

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
