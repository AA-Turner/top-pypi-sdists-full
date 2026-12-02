from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ListStoreFormsResponse200FormsItem")


@_attrs_define
class ListStoreFormsResponse200FormsItem:
    """
    Attributes:
        id (str): The form's public id.
        title (str):
        intro (str):
        button_label (str):
        consent_text (str): The consent sentence the plugin must show beside the required tick box.
        locale (str):
        list_name (str):
    """

    id: str
    title: str
    intro: str
    button_label: str
    consent_text: str
    locale: str
    list_name: str

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        title = self.title

        intro = self.intro

        button_label = self.button_label

        consent_text = self.consent_text

        locale = self.locale

        list_name = self.list_name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "title": title,
                "intro": intro,
                "button_label": button_label,
                "consent_text": consent_text,
                "locale": locale,
                "list_name": list_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        title = d.pop("title")

        intro = d.pop("intro")

        button_label = d.pop("button_label")

        consent_text = d.pop("consent_text")

        locale = d.pop("locale")

        list_name = d.pop("list_name")

        list_store_forms_response_200_forms_item = cls(
            id=id,
            title=title,
            intro=intro,
            button_label=button_label,
            consent_text=consent_text,
            locale=locale,
            list_name=list_name,
        )

        return list_store_forms_response_200_forms_item
