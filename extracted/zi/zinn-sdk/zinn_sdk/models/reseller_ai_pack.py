from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.reseller_ai_pack_retail_source import ResellerAiPackRetailSource

T = TypeVar("T", bound="ResellerAiPack")


@_attrs_define
class ResellerAiPack:
    """
    Attributes:
        code (str):
        name (str):
        grant_micros (int): Credit granted, in USD **micros** — a millionth of one US dollar, so one cent is 10,000
            micros. Micros rather than minor units because a single model call costs a fraction of a cent and rounding each
            one up to a penny over-bills by two orders of magnitude.
        list_price_minor (int): What Zinn® charges a direct customer, integer minor units of `currency`.
        wholesale_price_minor (int): What you pay Zinn® — list less your wholesale discount on AI credit.
        retail_price_minor (int): What your client pays you. Defaults to `list_price_minor`.
        retail_source (ResellerAiPackRetailSource): `price_list` when you set this number, `default` when it is Zinn®'s.
            Sent rather than left to be inferred: comparing the retail and list amounts gets it wrong the moment a reseller
            deliberately prices at exactly our list.
        is_active (bool):
        currency (str):
    """

    code: str
    name: str
    grant_micros: int
    list_price_minor: int
    wholesale_price_minor: int
    retail_price_minor: int
    retail_source: ResellerAiPackRetailSource
    is_active: bool
    currency: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        grant_micros = self.grant_micros

        list_price_minor = self.list_price_minor

        wholesale_price_minor = self.wholesale_price_minor

        retail_price_minor = self.retail_price_minor

        retail_source = self.retail_source.value

        is_active = self.is_active

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "name": name,
                "grant_micros": grant_micros,
                "list_price_minor": list_price_minor,
                "wholesale_price_minor": wholesale_price_minor,
                "retail_price_minor": retail_price_minor,
                "retail_source": retail_source,
                "is_active": is_active,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        grant_micros = d.pop("grant_micros")

        list_price_minor = d.pop("list_price_minor")

        wholesale_price_minor = d.pop("wholesale_price_minor")

        retail_price_minor = d.pop("retail_price_minor")

        retail_source = ResellerAiPackRetailSource(d.pop("retail_source"))

        is_active = d.pop("is_active")

        currency = d.pop("currency")

        reseller_ai_pack = cls(
            code=code,
            name=name,
            grant_micros=grant_micros,
            list_price_minor=list_price_minor,
            wholesale_price_minor=wholesale_price_minor,
            retail_price_minor=retail_price_minor,
            retail_source=retail_source,
            is_active=is_active,
            currency=currency,
        )

        return reseller_ai_pack
