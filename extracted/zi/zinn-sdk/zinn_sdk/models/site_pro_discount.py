from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_pro_discount_state import SiteProDiscountState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.pro_discount_code import ProDiscountCode
    from ..models.pro_discount_terms import ProDiscountTerms
    from ..models.site_pro_discount_offer_type_0 import SiteProDiscountOfferType0


T = TypeVar("T", bound="SiteProDiscount")


@_attrs_define
class SiteProDiscount:
    """
    Attributes:
        terms (ProDiscountTerms): The hosting-customer discount's terms, read from the plugin registry.
        offer (None | SiteProDiscountOfferType0):
        state (SiteProDiscountState): `unavailable` means the store could not be reached just now — try again; it is
            never the customer's fault and never names a vendor.
        code (None | ProDiscountCode | Unset):
    """

    terms: ProDiscountTerms
    offer: None | SiteProDiscountOfferType0
    state: SiteProDiscountState
    code: None | ProDiscountCode | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.pro_discount_code import ProDiscountCode  # noqa: PLC0415
        from ..models.site_pro_discount_offer_type_0 import SiteProDiscountOfferType0  # noqa: PLC0415

        terms = self.terms.to_dict()

        offer: dict[str, Any] | None
        if isinstance(self.offer, SiteProDiscountOfferType0):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        state = self.state.value

        code: dict[str, Any] | None | Unset
        if isinstance(self.code, Unset):
            code = UNSET
        elif isinstance(self.code, ProDiscountCode):
            code = self.code.to_dict()
        else:
            code = self.code

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "terms": terms,
                "offer": offer,
                "state": state,
            }
        )
        if code is not UNSET:
            field_dict["code"] = code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pro_discount_code import ProDiscountCode  # noqa: PLC0415
        from ..models.pro_discount_terms import ProDiscountTerms  # noqa: PLC0415
        from ..models.site_pro_discount_offer_type_0 import SiteProDiscountOfferType0  # noqa: PLC0415

        d = dict(src_dict)
        terms = ProDiscountTerms.from_dict(d.pop("terms"))

        def _parse_offer(data: object) -> None | SiteProDiscountOfferType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_0 = SiteProDiscountOfferType0.from_dict(data)

                return offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteProDiscountOfferType0, data)

        offer = _parse_offer(d.pop("offer"))

        state = SiteProDiscountState(d.pop("state"))

        def _parse_code(data: object) -> None | ProDiscountCode | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                code_type_1 = ProDiscountCode.from_dict(data)

                return code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | ProDiscountCode | Unset, data)

        code = _parse_code(d.pop("code", UNSET))

        site_pro_discount = cls(
            terms=terms,
            offer=offer,
            state=state,
            code=code,
        )

        return site_pro_discount
