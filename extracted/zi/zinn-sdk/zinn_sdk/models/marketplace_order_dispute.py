from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_order_dispute_refusal_code_type_1 import MarketplaceOrderDisputeRefusalCodeType1
from ..models.marketplace_order_dispute_refusal_code_type_2_type_1 import MarketplaceOrderDisputeRefusalCodeType2Type1
from ..models.marketplace_order_dispute_refusal_code_type_3_type_1 import MarketplaceOrderDisputeRefusalCodeType3Type1

if TYPE_CHECKING:
    from ..models.marketplace_order_dispute_dispute_type_0 import MarketplaceOrderDisputeDisputeType0


T = TypeVar("T", bound="MarketplaceOrderDispute")


@_attrs_define
class MarketplaceOrderDispute:
    """A marketplace order's dispute, as the buyer or seller sees it (W43-74).

    Attributes:
        sale_id (UUID):
        state (str):
        is_buyer (bool):
        can_raise (bool):
        refusal_code (MarketplaceOrderDisputeRefusalCodeType1 | MarketplaceOrderDisputeRefusalCodeType2Type1 |
            MarketplaceOrderDisputeRefusalCodeType3Type1 | None):
        dispute (MarketplaceOrderDisputeDisputeType0 | None):
    """

    sale_id: UUID
    state: str
    is_buyer: bool
    can_raise: bool
    refusal_code: (
        MarketplaceOrderDisputeRefusalCodeType1
        | MarketplaceOrderDisputeRefusalCodeType2Type1
        | MarketplaceOrderDisputeRefusalCodeType3Type1
        | None
    )
    dispute: MarketplaceOrderDisputeDisputeType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_order_dispute_dispute_type_0 import MarketplaceOrderDisputeDisputeType0  # noqa: PLC0415

        sale_id = str(self.sale_id)

        state = self.state

        is_buyer = self.is_buyer

        can_raise = self.can_raise

        refusal_code: None | str
        if isinstance(self.refusal_code, MarketplaceOrderDisputeRefusalCodeType1):
            refusal_code = self.refusal_code.value
        elif isinstance(self.refusal_code, MarketplaceOrderDisputeRefusalCodeType2Type1):
            refusal_code = self.refusal_code.value
        elif isinstance(self.refusal_code, MarketplaceOrderDisputeRefusalCodeType3Type1):
            refusal_code = self.refusal_code.value
        else:
            refusal_code = self.refusal_code

        dispute: dict[str, Any] | None
        if isinstance(self.dispute, MarketplaceOrderDisputeDisputeType0):
            dispute = self.dispute.to_dict()
        else:
            dispute = self.dispute

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sale_id": sale_id,
                "state": state,
                "is_buyer": is_buyer,
                "can_raise": can_raise,
                "refusal_code": refusal_code,
                "dispute": dispute,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_order_dispute_dispute_type_0 import MarketplaceOrderDisputeDisputeType0  # noqa: PLC0415

        d = dict(src_dict)
        sale_id = UUID(d.pop("sale_id"))

        state = d.pop("state")

        is_buyer = d.pop("is_buyer")

        can_raise = d.pop("can_raise")

        def _parse_refusal_code(
            data: object,
        ) -> (
            MarketplaceOrderDisputeRefusalCodeType1
            | MarketplaceOrderDisputeRefusalCodeType2Type1
            | MarketplaceOrderDisputeRefusalCodeType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_code_type_1 = MarketplaceOrderDisputeRefusalCodeType1(data)

                return refusal_code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_code_type_2_type_1 = MarketplaceOrderDisputeRefusalCodeType2Type1(data)

                return refusal_code_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_code_type_3_type_1 = MarketplaceOrderDisputeRefusalCodeType3Type1(data)

                return refusal_code_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MarketplaceOrderDisputeRefusalCodeType1
                | MarketplaceOrderDisputeRefusalCodeType2Type1
                | MarketplaceOrderDisputeRefusalCodeType3Type1
                | None,
                data,
            )

        refusal_code = _parse_refusal_code(d.pop("refusal_code"))

        def _parse_dispute(data: object) -> MarketplaceOrderDisputeDisputeType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                dispute_type_0 = MarketplaceOrderDisputeDisputeType0.from_dict(data)

                return dispute_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceOrderDisputeDisputeType0 | None, data)

        dispute = _parse_dispute(d.pop("dispute"))

        marketplace_order_dispute = cls(
            sale_id=sale_id,
            state=state,
            is_buyer=is_buyer,
            can_raise=can_raise,
            refusal_code=refusal_code,
            dispute=dispute,
        )

        marketplace_order_dispute.additional_properties = d
        return marketplace_order_dispute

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
