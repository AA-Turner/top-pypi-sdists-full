from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_autopilot_order_kind import PartnerSeoAutopilotOrderKind
from ..models.partner_seo_autopilot_order_status import PartnerSeoAutopilotOrderStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_seo_autopilot_order_billed import PartnerSeoAutopilotOrderBilled
    from ..models.partner_seo_autopilot_order_deliverables_item import PartnerSeoAutopilotOrderDeliverablesItem
    from ..models.partner_seo_order_dispute import PartnerSeoOrderDispute


T = TypeVar("T", bound="PartnerSeoAutopilotOrder")


@_attrs_define
class PartnerSeoAutopilotOrder:
    """
    Attributes:
        order_id (UUID):
        human_ref (str):
        offer_code (str):
        kind (PartnerSeoAutopilotOrderKind):
        status (PartnerSeoAutopilotOrderStatus):
        billed (PartnerSeoAutopilotOrderBilled): What reaches your statement for this order; `0` when cancelled or a
            test.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        deliverables_version (str):
        deliverables (list[PartnerSeoAutopilotOrderDeliverablesItem]):
        buyer_ref (None | str | Unset):
        status_reason (None | str | Unset): `test_customer`, `cancelled_by_partner`, `fulfilment_failed`,
            `site_fix_held` (an AI site fix staff must look at), `site_fix_rolled_back` (the change broke the site, so every
            file was restored), or null.
        brand_id (None | str | Unset):
        dispute (None | PartnerSeoOrderDispute | Unset): The order's latest dispute (contract §7a), or null when it has
            none.
    """

    order_id: UUID
    human_ref: str
    offer_code: str
    kind: PartnerSeoAutopilotOrderKind
    status: PartnerSeoAutopilotOrderStatus
    billed: PartnerSeoAutopilotOrderBilled
    created_at: datetime.datetime
    updated_at: datetime.datetime
    deliverables_version: str
    deliverables: list[PartnerSeoAutopilotOrderDeliverablesItem]
    buyer_ref: None | str | Unset = UNSET
    status_reason: None | str | Unset = UNSET
    brand_id: None | str | Unset = UNSET
    dispute: None | PartnerSeoOrderDispute | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.partner_seo_order_dispute import PartnerSeoOrderDispute  # noqa: PLC0415

        order_id = str(self.order_id)

        human_ref = self.human_ref

        offer_code = self.offer_code

        kind = self.kind.value

        status = self.status.value

        billed = self.billed.to_dict()

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        deliverables_version = self.deliverables_version

        deliverables = []
        for deliverables_item_data in self.deliverables:
            deliverables_item = deliverables_item_data.to_dict()
            deliverables.append(deliverables_item)

        buyer_ref: None | str | Unset
        if isinstance(self.buyer_ref, Unset):
            buyer_ref = UNSET
        else:
            buyer_ref = self.buyer_ref

        status_reason: None | str | Unset
        if isinstance(self.status_reason, Unset):
            status_reason = UNSET
        else:
            status_reason = self.status_reason

        brand_id: None | str | Unset
        if isinstance(self.brand_id, Unset):
            brand_id = UNSET
        else:
            brand_id = self.brand_id

        dispute: dict[str, Any] | None | Unset
        if isinstance(self.dispute, Unset):
            dispute = UNSET
        elif isinstance(self.dispute, PartnerSeoOrderDispute):
            dispute = self.dispute.to_dict()
        else:
            dispute = self.dispute

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "human_ref": human_ref,
                "offer_code": offer_code,
                "kind": kind,
                "status": status,
                "billed": billed,
                "created_at": created_at,
                "updated_at": updated_at,
                "deliverables_version": deliverables_version,
                "deliverables": deliverables,
            }
        )
        if buyer_ref is not UNSET:
            field_dict["buyer_ref"] = buyer_ref
        if status_reason is not UNSET:
            field_dict["status_reason"] = status_reason
        if brand_id is not UNSET:
            field_dict["brand_id"] = brand_id
        if dispute is not UNSET:
            field_dict["dispute"] = dispute

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_autopilot_order_billed import PartnerSeoAutopilotOrderBilled  # noqa: PLC0415
        from ..models.partner_seo_autopilot_order_deliverables_item import PartnerSeoAutopilotOrderDeliverablesItem  # noqa: PLC0415
        from ..models.partner_seo_order_dispute import PartnerSeoOrderDispute  # noqa: PLC0415

        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        human_ref = d.pop("human_ref")

        offer_code = d.pop("offer_code")

        kind = PartnerSeoAutopilotOrderKind(d.pop("kind"))

        status = PartnerSeoAutopilotOrderStatus(d.pop("status"))

        billed = PartnerSeoAutopilotOrderBilled.from_dict(d.pop("billed"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        deliverables_version = d.pop("deliverables_version")

        deliverables = []
        _deliverables = d.pop("deliverables")
        for deliverables_item_data in _deliverables:
            deliverables_item = PartnerSeoAutopilotOrderDeliverablesItem.from_dict(deliverables_item_data)

            deliverables.append(deliverables_item)

        def _parse_buyer_ref(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        buyer_ref = _parse_buyer_ref(d.pop("buyer_ref", UNSET))

        def _parse_status_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        status_reason = _parse_status_reason(d.pop("status_reason", UNSET))

        def _parse_brand_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        brand_id = _parse_brand_id(d.pop("brand_id", UNSET))

        def _parse_dispute(data: object) -> None | PartnerSeoOrderDispute | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                dispute_type_1 = PartnerSeoOrderDispute.from_dict(data)

                return dispute_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerSeoOrderDispute | Unset, data)

        dispute = _parse_dispute(d.pop("dispute", UNSET))

        partner_seo_autopilot_order = cls(
            order_id=order_id,
            human_ref=human_ref,
            offer_code=offer_code,
            kind=kind,
            status=status,
            billed=billed,
            created_at=created_at,
            updated_at=updated_at,
            deliverables_version=deliverables_version,
            deliverables=deliverables,
            buyer_ref=buyer_ref,
            status_reason=status_reason,
            brand_id=brand_id,
            dispute=dispute,
        )

        partner_seo_autopilot_order.additional_properties = d
        return partner_seo_autopilot_order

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
