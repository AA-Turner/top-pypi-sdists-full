from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_order_dispute_status import PartnerSeoOrderDisputeStatus

if TYPE_CHECKING:
    from ..models.partner_seo_order_dispute_credit_type_1 import PartnerSeoOrderDisputeCreditType1


T = TypeVar("T", bound="PartnerSeoOrderDispute")


@_attrs_define
class PartnerSeoOrderDispute:
    """
    Attributes:
        status (PartnerSeoOrderDisputeStatus):
        status_reason (None | str): Why staff decided as they did (null while open).
        credit (None | PartnerSeoOrderDisputeCreditType1): Accepted only: the credit that comes off your next statement
            (same currency, at most the billed amount less earlier credits on the order). Never money moved.
    """

    status: PartnerSeoOrderDisputeStatus
    status_reason: None | str
    credit: None | PartnerSeoOrderDisputeCreditType1
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.partner_seo_order_dispute_credit_type_1 import PartnerSeoOrderDisputeCreditType1  # noqa: PLC0415

        status = self.status.value

        status_reason: None | str
        status_reason = self.status_reason

        credit: dict[str, Any] | None
        if isinstance(self.credit, PartnerSeoOrderDisputeCreditType1):
            credit = self.credit.to_dict()
        else:
            credit = self.credit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "status_reason": status_reason,
                "credit": credit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_order_dispute_credit_type_1 import PartnerSeoOrderDisputeCreditType1  # noqa: PLC0415

        d = dict(src_dict)
        status = PartnerSeoOrderDisputeStatus(d.pop("status"))

        def _parse_status_reason(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        status_reason = _parse_status_reason(d.pop("status_reason"))

        def _parse_credit(data: object) -> None | PartnerSeoOrderDisputeCreditType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                credit_type_1 = PartnerSeoOrderDisputeCreditType1.from_dict(data)

                return credit_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerSeoOrderDisputeCreditType1, data)

        credit = _parse_credit(d.pop("credit"))

        partner_seo_order_dispute = cls(
            status=status,
            status_reason=status_reason,
            credit=credit,
        )

        partner_seo_order_dispute.additional_properties = d
        return partner_seo_order_dispute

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
