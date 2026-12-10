from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.pro_discount_offer_state import ProDiscountOfferState

if TYPE_CHECKING:
    from ..models.pro_discount_code import ProDiscountCode


T = TypeVar("T", bound="ProDiscountOffer")


@_attrs_define
class ProDiscountOffer:
    """
    Attributes:
        product (str): The Pro product's key — what `getProDiscountCode` takes. Example: tranzly.
        name (str):  Example: Tranzly Pro.
        plugin (str): The free plugin it upgrades (the one installed on hosted sites). Example: tranzly.
        plugin_name (str):  Example: Tranzly.
        edition (str):  Example: tranzly-pro.
        from_annual_minor (int): The cheapest paid plan's annual price, in minor units of `currency` (never a float).
            The discount percent applies to the first payment. Example: 4900.
        currency (str): ISO 4217 code, upper case. Example: USD.
        state (ProDiscountOfferState): `available` — ask for a code; `active` — you hold a live code; `redeemed` — you
            have used your discount for this plugin.
        code (None | ProDiscountCode):
    """

    product: str
    name: str
    plugin: str
    plugin_name: str
    edition: str
    from_annual_minor: int
    currency: str
    state: ProDiscountOfferState
    code: None | ProDiscountCode

    def to_dict(self) -> dict[str, Any]:
        from ..models.pro_discount_code import ProDiscountCode  # noqa: PLC0415

        product = self.product

        name = self.name

        plugin = self.plugin

        plugin_name = self.plugin_name

        edition = self.edition

        from_annual_minor = self.from_annual_minor

        currency = self.currency

        state = self.state.value

        code: dict[str, Any] | None
        if isinstance(self.code, ProDiscountCode):
            code = self.code.to_dict()
        else:
            code = self.code

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product": product,
                "name": name,
                "plugin": plugin,
                "plugin_name": plugin_name,
                "edition": edition,
                "from_annual_minor": from_annual_minor,
                "currency": currency,
                "state": state,
                "code": code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pro_discount_code import ProDiscountCode  # noqa: PLC0415

        d = dict(src_dict)
        product = d.pop("product")

        name = d.pop("name")

        plugin = d.pop("plugin")

        plugin_name = d.pop("plugin_name")

        edition = d.pop("edition")

        from_annual_minor = d.pop("from_annual_minor")

        currency = d.pop("currency")

        state = ProDiscountOfferState(d.pop("state"))

        def _parse_code(data: object) -> None | ProDiscountCode:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                code_type_1 = ProDiscountCode.from_dict(data)

                return code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ProDiscountCode, data)

        code = _parse_code(d.pop("code"))

        pro_discount_offer = cls(
            product=product,
            name=name,
            plugin=plugin,
            plugin_name=plugin_name,
            edition=edition,
            from_annual_minor=from_annual_minor,
            currency=currency,
            state=state,
            code=code,
        )

        return pro_discount_offer
