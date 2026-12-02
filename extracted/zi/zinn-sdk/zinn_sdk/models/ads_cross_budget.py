from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_cross_budget_mode import AdsCrossBudgetMode

if TYPE_CHECKING:
    from ..models.ads_cross_budget_last_apply_type_0 import AdsCrossBudgetLastApplyType0
    from ..models.ads_cross_budget_network import AdsCrossBudgetNetwork
    from ..models.ads_cross_budget_proposal import AdsCrossBudgetProposal


T = TypeVar("T", bound="AdsCrossBudget")


@_attrs_define
class AdsCrossBudget:
    """
    Attributes:
        org_id (UUID):
        ceiling_minor (int | None):
        currency (None | str):
        mode (AdsCrossBudgetMode):
        measured_at (datetime.datetime | None):
        networks (list[AdsCrossBudgetNetwork]):
        proposal (AdsCrossBudgetProposal):
        last_apply (AdsCrossBudgetLastApplyType0 | None):
    """

    org_id: UUID
    ceiling_minor: int | None
    currency: None | str
    mode: AdsCrossBudgetMode
    measured_at: datetime.datetime | None
    networks: list[AdsCrossBudgetNetwork]
    proposal: AdsCrossBudgetProposal
    last_apply: AdsCrossBudgetLastApplyType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_cross_budget_last_apply_type_0 import AdsCrossBudgetLastApplyType0  # noqa: PLC0415

        org_id = str(self.org_id)

        ceiling_minor: int | None
        ceiling_minor = self.ceiling_minor

        currency: None | str
        currency = self.currency

        mode = self.mode.value

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        networks = []
        for networks_item_data in self.networks:
            networks_item = networks_item_data.to_dict()
            networks.append(networks_item)

        proposal = self.proposal.to_dict()

        last_apply: dict[str, Any] | None
        if isinstance(self.last_apply, AdsCrossBudgetLastApplyType0):
            last_apply = self.last_apply.to_dict()
        else:
            last_apply = self.last_apply

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "ceiling_minor": ceiling_minor,
                "currency": currency,
                "mode": mode,
                "measured_at": measured_at,
                "networks": networks,
                "proposal": proposal,
                "last_apply": last_apply,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_cross_budget_last_apply_type_0 import AdsCrossBudgetLastApplyType0  # noqa: PLC0415
        from ..models.ads_cross_budget_network import AdsCrossBudgetNetwork  # noqa: PLC0415
        from ..models.ads_cross_budget_proposal import AdsCrossBudgetProposal  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        def _parse_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ceiling_minor = _parse_ceiling_minor(d.pop("ceiling_minor"))

        def _parse_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        currency = _parse_currency(d.pop("currency"))

        mode = AdsCrossBudgetMode(d.pop("mode"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        networks = []
        _networks = d.pop("networks")
        for networks_item_data in _networks:
            networks_item = AdsCrossBudgetNetwork.from_dict(networks_item_data)

            networks.append(networks_item)

        proposal = AdsCrossBudgetProposal.from_dict(d.pop("proposal"))

        def _parse_last_apply(data: object) -> AdsCrossBudgetLastApplyType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_apply_type_0 = AdsCrossBudgetLastApplyType0.from_dict(data)

                return last_apply_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsCrossBudgetLastApplyType0 | None, data)

        last_apply = _parse_last_apply(d.pop("last_apply"))

        ads_cross_budget = cls(
            org_id=org_id,
            ceiling_minor=ceiling_minor,
            currency=currency,
            mode=mode,
            measured_at=measured_at,
            networks=networks,
            proposal=proposal,
            last_apply=last_apply,
        )

        ads_cross_budget.additional_properties = d
        return ads_cross_budget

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
