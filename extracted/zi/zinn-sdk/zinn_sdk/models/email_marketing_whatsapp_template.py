from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="EmailMarketingWhatsappTemplate")


@_attrs_define
class EmailMarketingWhatsappTemplate:
    """
    Attributes:
        name (str):
        language (str):
        status (str): Meta's review status: APPROVED, PENDING, REJECTED, PAUSED, ...
        category (str):
    """

    name: str
    language: str
    status: str
    category: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        language = self.language

        status = self.status

        category = self.category

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "language": language,
                "status": status,
                "category": category,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        language = d.pop("language")

        status = d.pop("status")

        category = d.pop("category")

        email_marketing_whatsapp_template = cls(
            name=name,
            language=language,
            status=status,
            category=category,
        )

        return email_marketing_whatsapp_template
