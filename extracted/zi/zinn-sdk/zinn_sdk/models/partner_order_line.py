from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_order_line_kind import PartnerOrderLineKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.order_line_hold import OrderLineHold
    from ..models.partner_order_domain import PartnerOrderDomain


T = TypeVar("T", bound="PartnerOrderLine")


@_attrs_define
class PartnerOrderLine:
    """
    Attributes:
        line_id (UUID): The order line's id; a `local_presence_addon` item names it as `held_line_id`.
        kind (PartnerOrderLineKind):
        waiting_for_local_presence (bool): `true` when the registry refused the owner as not local and the line is held:
            place a domain order with a `local_presence_addon` item naming this `line_id` to release it.
        domain_name (str):
        period_years (int):
        amount_minor (int):
        domain (None | PartnerOrderDomain | Unset): Only on `getPartnerDomainOrder`: the domain this line became, or
            `null` until provisioning has created it.
        hold (None | OrderLineHold | Unset): Only on `getPartnerDomainOrder`: why the line is held, or `null` when it is
            not.
    """

    line_id: UUID
    kind: PartnerOrderLineKind
    waiting_for_local_presence: bool
    domain_name: str
    period_years: int
    amount_minor: int
    domain: None | PartnerOrderDomain | Unset = UNSET
    hold: None | OrderLineHold | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.order_line_hold import OrderLineHold  # noqa: PLC0415
        from ..models.partner_order_domain import PartnerOrderDomain  # noqa: PLC0415

        line_id = str(self.line_id)

        kind = self.kind.value

        waiting_for_local_presence = self.waiting_for_local_presence

        domain_name = self.domain_name

        period_years = self.period_years

        amount_minor = self.amount_minor

        domain: dict[str, Any] | None | Unset
        if isinstance(self.domain, Unset):
            domain = UNSET
        elif isinstance(self.domain, PartnerOrderDomain):
            domain = self.domain.to_dict()
        else:
            domain = self.domain

        hold: dict[str, Any] | None | Unset
        if isinstance(self.hold, Unset):
            hold = UNSET
        elif isinstance(self.hold, OrderLineHold):
            hold = self.hold.to_dict()
        else:
            hold = self.hold

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line_id": line_id,
                "kind": kind,
                "waiting_for_local_presence": waiting_for_local_presence,
                "domain_name": domain_name,
                "period_years": period_years,
                "amount_minor": amount_minor,
            }
        )
        if domain is not UNSET:
            field_dict["domain"] = domain
        if hold is not UNSET:
            field_dict["hold"] = hold

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.order_line_hold import OrderLineHold  # noqa: PLC0415
        from ..models.partner_order_domain import PartnerOrderDomain  # noqa: PLC0415

        d = dict(src_dict)
        line_id = UUID(d.pop("line_id"))

        kind = PartnerOrderLineKind(d.pop("kind"))

        waiting_for_local_presence = d.pop("waiting_for_local_presence")

        domain_name = d.pop("domain_name")

        period_years = d.pop("period_years")

        amount_minor = d.pop("amount_minor")

        def _parse_domain(data: object) -> None | PartnerOrderDomain | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                domain_type_0 = PartnerOrderDomain.from_dict(data)

                return domain_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerOrderDomain | Unset, data)

        domain = _parse_domain(d.pop("domain", UNSET))

        def _parse_hold(data: object) -> None | OrderLineHold | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                hold_type_0 = OrderLineHold.from_dict(data)

                return hold_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrderLineHold | Unset, data)

        hold = _parse_hold(d.pop("hold", UNSET))

        partner_order_line = cls(
            line_id=line_id,
            kind=kind,
            waiting_for_local_presence=waiting_for_local_presence,
            domain_name=domain_name,
            period_years=period_years,
            amount_minor=amount_minor,
            domain=domain,
            hold=hold,
        )

        partner_order_line.additional_properties = d
        return partner_order_line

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
