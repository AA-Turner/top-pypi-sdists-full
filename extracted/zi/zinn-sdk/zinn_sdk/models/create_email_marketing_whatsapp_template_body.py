from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.create_email_marketing_whatsapp_template_body_category import (
    CreateEmailMarketingWhatsappTemplateBodyCategory,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateEmailMarketingWhatsappTemplateBody")


@_attrs_define
class CreateEmailMarketingWhatsappTemplateBody:
    """
    Attributes:
        name (str):
        language (str):
        body (str):
        category (CreateEmailMarketingWhatsappTemplateBodyCategory):
        examples (list[str] | Unset): One example value per `{{n}}` placeholder in `body`, in order.
    """

    name: str
    language: str
    body: str
    category: CreateEmailMarketingWhatsappTemplateBodyCategory
    examples: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        language = self.language

        body = self.body

        category = self.category.value

        examples: list[str] | Unset = UNSET
        if not isinstance(self.examples, Unset):
            examples = self.examples

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "language": language,
                "body": body,
                "category": category,
            }
        )
        if examples is not UNSET:
            field_dict["examples"] = examples

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        language = d.pop("language")

        body = d.pop("body")

        category = CreateEmailMarketingWhatsappTemplateBodyCategory(d.pop("category"))

        examples = cast(list[str], d.pop("examples", UNSET))

        create_email_marketing_whatsapp_template_body = cls(
            name=name,
            language=language,
            body=body,
            category=category,
            examples=examples,
        )

        return create_email_marketing_whatsapp_template_body
