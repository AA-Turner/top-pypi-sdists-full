from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.entitlement_usage_source import EntitlementUsageSource

if TYPE_CHECKING:
    from ..models.entitlement_allowance import EntitlementAllowance
    from ..models.entitlement_feature import EntitlementFeature


T = TypeVar("T", bound="EntitlementUsage")


@_attrs_define
class EntitlementUsage:
    """Everything an organization bought and how much of it is used.

    Attributes:
        entitling_org_id (None | UUID): The organization whose plan grants these — the caller's own org or an ancestor.
            Null when nothing in the chain grants anything.
        source (EntitlementUsageSource): Where the grant came from. The customer's next move differs: a `staff` grant is
            not upgradable, a `subscription` one is, and `none` means there is nothing to upgrade *from* — buy a plan rather
            than change tier.
        plan_name (None | str): The newest live plan's name. When `plan_count` is above 1 the allowances are the SUM of
            every live plan (ADR 0036), so name the count, not only this plan. Example: Reseller Launch.
        plan_count (int): How many live plans pool into these allowances (P2-114). 0 for a staff grant, a Boards-only
            grant or no plan; 1 for a single plan.
        has_plan (bool):
        allowances (list[EntitlementAllowance]):
        features (list[EntitlementFeature]):
    """

    entitling_org_id: None | UUID
    source: EntitlementUsageSource
    plan_name: None | str
    plan_count: int
    has_plan: bool
    allowances: list[EntitlementAllowance]
    features: list[EntitlementFeature]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entitling_org_id: None | str
        if isinstance(self.entitling_org_id, UUID):
            entitling_org_id = str(self.entitling_org_id)
        else:
            entitling_org_id = self.entitling_org_id

        source = self.source.value

        plan_name: None | str
        plan_name = self.plan_name

        plan_count = self.plan_count

        has_plan = self.has_plan

        allowances = []
        for allowances_item_data in self.allowances:
            allowances_item = allowances_item_data.to_dict()
            allowances.append(allowances_item)

        features = []
        for features_item_data in self.features:
            features_item = features_item_data.to_dict()
            features.append(features_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "entitling_org_id": entitling_org_id,
                "source": source,
                "plan_name": plan_name,
                "plan_count": plan_count,
                "has_plan": has_plan,
                "allowances": allowances,
                "features": features,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.entitlement_allowance import EntitlementAllowance  # noqa: PLC0415
        from ..models.entitlement_feature import EntitlementFeature  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_entitling_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                entitling_org_id_type_1 = UUID(data)

                return entitling_org_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        entitling_org_id = _parse_entitling_org_id(d.pop("entitling_org_id"))

        source = EntitlementUsageSource(d.pop("source"))

        def _parse_plan_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        plan_name = _parse_plan_name(d.pop("plan_name"))

        plan_count = d.pop("plan_count")

        has_plan = d.pop("has_plan")

        allowances = []
        _allowances = d.pop("allowances")
        for allowances_item_data in _allowances:
            allowances_item = EntitlementAllowance.from_dict(allowances_item_data)

            allowances.append(allowances_item)

        features = []
        _features = d.pop("features")
        for features_item_data in _features:
            features_item = EntitlementFeature.from_dict(features_item_data)

            features.append(features_item)

        entitlement_usage = cls(
            entitling_org_id=entitling_org_id,
            source=source,
            plan_name=plan_name,
            plan_count=plan_count,
            has_plan=has_plan,
            allowances=allowances,
            features=features,
        )

        entitlement_usage.additional_properties = d
        return entitlement_usage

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
