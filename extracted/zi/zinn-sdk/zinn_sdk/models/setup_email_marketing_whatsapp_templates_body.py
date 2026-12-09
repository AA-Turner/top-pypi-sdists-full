from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetupEmailMarketingWhatsappTemplatesBody")


@_attrs_define
class SetupEmailMarketingWhatsappTemplatesBody:
    """
    Attributes:
        languages (list[str] | Unset):
    """

    languages: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        languages: list[str] | Unset = UNSET
        if not isinstance(self.languages, Unset):
            languages = self.languages

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if languages is not UNSET:
            field_dict["languages"] = languages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        languages = cast(list[str], d.pop("languages", UNSET))

        setup_email_marketing_whatsapp_templates_body = cls(
            languages=languages,
        )

        return setup_email_marketing_whatsapp_templates_body
