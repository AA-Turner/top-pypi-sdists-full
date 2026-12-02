from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.top_up_and_pay_result_outcome import TopUpAndPayResultOutcome

if TYPE_CHECKING:
    from ..models.client_wallet_top_up import ClientWalletTopUp
    from ..models.order import Order


T = TypeVar("T", bound="TopUpAndPayResult")


@_attrs_define
class TopUpAndPayResult:
    """
    Attributes:
        outcome (TopUpAndPayResultOutcome):
        order (Order):
        top_up (ClientWalletTopUp | None): The credit top-up (null when the order was already paid).
    """

    outcome: TopUpAndPayResultOutcome
    order: Order
    top_up: ClientWalletTopUp | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.client_wallet_top_up import ClientWalletTopUp  # noqa: PLC0415

        outcome = self.outcome.value

        order = self.order.to_dict()

        top_up: dict[str, Any] | None
        if isinstance(self.top_up, ClientWalletTopUp):
            top_up = self.top_up.to_dict()
        else:
            top_up = self.top_up

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
                "order": order,
                "top_up": top_up,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_wallet_top_up import ClientWalletTopUp  # noqa: PLC0415
        from ..models.order import Order  # noqa: PLC0415

        d = dict(src_dict)
        outcome = TopUpAndPayResultOutcome(d.pop("outcome"))

        order = Order.from_dict(d.pop("order"))

        def _parse_top_up(data: object) -> ClientWalletTopUp | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                top_up_type_0 = ClientWalletTopUp.from_dict(data)

                return top_up_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ClientWalletTopUp | None, data)

        top_up = _parse_top_up(d.pop("top_up"))

        top_up_and_pay_result = cls(
            outcome=outcome,
            order=order,
            top_up=top_up,
        )

        top_up_and_pay_result.additional_properties = d
        return top_up_and_pay_result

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
