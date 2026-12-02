from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.email_marketing_whatsapp_health_reasons_item_code import EmailMarketingWhatsappHealthReasonsItemCode
from ..models.email_marketing_whatsapp_health_reasons_item_fix_where import (
    EmailMarketingWhatsappHealthReasonsItemFixWhere,
)

T = TypeVar("T", bound="EmailMarketingWhatsappHealthReasonsItem")


@_attrs_define
class EmailMarketingWhatsappHealthReasonsItem:
    """
    Attributes:
        code (EmailMarketingWhatsappHealthReasonsItemCode):
        blocking (bool):
        fix_where (EmailMarketingWhatsappHealthReasonsItemFixWhere):
        fix_url (str):
        meta_code (int): Meta's numeric code (0 when none).
    """

    code: EmailMarketingWhatsappHealthReasonsItemCode
    blocking: bool
    fix_where: EmailMarketingWhatsappHealthReasonsItemFixWhere
    fix_url: str
    meta_code: int

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        blocking = self.blocking

        fix_where = self.fix_where.value

        fix_url = self.fix_url

        meta_code = self.meta_code

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "blocking": blocking,
                "fix_where": fix_where,
                "fix_url": fix_url,
                "meta_code": meta_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = EmailMarketingWhatsappHealthReasonsItemCode(d.pop("code"))

        blocking = d.pop("blocking")

        fix_where = EmailMarketingWhatsappHealthReasonsItemFixWhere(d.pop("fix_where"))

        fix_url = d.pop("fix_url")

        meta_code = d.pop("meta_code")

        email_marketing_whatsapp_health_reasons_item = cls(
            code=code,
            blocking=blocking,
            fix_where=fix_where,
            fix_url=fix_url,
            meta_code=meta_code,
        )

        return email_marketing_whatsapp_health_reasons_item
