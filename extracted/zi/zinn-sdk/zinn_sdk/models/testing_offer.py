from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.testing_offer_line import TestingOfferLine

if TYPE_CHECKING:
    from ..models.testing_price import TestingPrice
    from ..models.testing_request import TestingRequest


T = TypeVar("T", bound="TestingOffer")


@_attrs_define
class TestingOffer:
    """
    Attributes:
        visible (bool): False = show nothing at all.
        eligible (bool):
        reason_code (str): Why not: not_a_customer_site, suspended, not_running, not_reachable, pull_request_preview.
            Empty when eligible or not visible.
        address (str):
        kind (str): A TestingKind, or empty.
        footprint_free (bool): Say first that strangers will visit and that Zinn Hub® sees the address.
        dismissed (list[TestingOfferLine]):
        request (None | TestingRequest):
        price (None | TestingPrice):
    """

    visible: bool
    eligible: bool
    reason_code: str
    address: str
    kind: str
    footprint_free: bool
    dismissed: list[TestingOfferLine]
    request: None | TestingRequest
    price: None | TestingPrice
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.testing_price import TestingPrice  # noqa: PLC0415
        from ..models.testing_request import TestingRequest  # noqa: PLC0415

        visible = self.visible

        eligible = self.eligible

        reason_code = self.reason_code

        address = self.address

        kind = self.kind

        footprint_free = self.footprint_free

        dismissed = []
        for dismissed_item_data in self.dismissed:
            dismissed_item = dismissed_item_data.value
            dismissed.append(dismissed_item)

        request: dict[str, Any] | None
        if isinstance(self.request, TestingRequest):
            request = self.request.to_dict()
        else:
            request = self.request

        price: dict[str, Any] | None
        if isinstance(self.price, TestingPrice):
            price = self.price.to_dict()
        else:
            price = self.price

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "visible": visible,
                "eligible": eligible,
                "reason_code": reason_code,
                "address": address,
                "kind": kind,
                "footprint_free": footprint_free,
                "dismissed": dismissed,
                "request": request,
                "price": price,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.testing_price import TestingPrice  # noqa: PLC0415
        from ..models.testing_request import TestingRequest  # noqa: PLC0415

        d = dict(src_dict)
        visible = d.pop("visible")

        eligible = d.pop("eligible")

        reason_code = d.pop("reason_code")

        address = d.pop("address")

        kind = d.pop("kind")

        footprint_free = d.pop("footprint_free")

        dismissed = []
        _dismissed = d.pop("dismissed")
        for dismissed_item_data in _dismissed:
            dismissed_item = TestingOfferLine(dismissed_item_data)

            dismissed.append(dismissed_item)

        def _parse_request(data: object) -> None | TestingRequest:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                request_type_1 = TestingRequest.from_dict(data)

                return request_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TestingRequest, data)

        request = _parse_request(d.pop("request"))

        def _parse_price(data: object) -> None | TestingPrice:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_type_1 = TestingPrice.from_dict(data)

                return price_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | TestingPrice, data)

        price = _parse_price(d.pop("price"))

        testing_offer = cls(
            visible=visible,
            eligible=eligible,
            reason_code=reason_code,
            address=address,
            kind=kind,
            footprint_free=footprint_free,
            dismissed=dismissed,
            request=request,
            price=price,
        )

        testing_offer.additional_properties = d
        return testing_offer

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
