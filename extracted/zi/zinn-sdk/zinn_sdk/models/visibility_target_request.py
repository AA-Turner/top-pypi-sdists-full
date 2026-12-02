from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_audit_kind import VisibilityAuditKind
from ..models.visibility_target_request_funding import VisibilityTargetRequestFunding
from ..types import UNSET, Unset

T = TypeVar("T", bound="VisibilityTargetRequest")


@_attrs_define
class VisibilityTargetRequest:
    """
    Attributes:
        domain (str):
        label (str | Unset):
        brand (str | Unset):
        category (str | Unset):
        market (str | Unset):
        kinds (list[VisibilityAuditKind] | Unset):
        cadence_days (int | Unset):
        funding (VisibilityTargetRequestFunding | Unset): `credits` switches the target to pay-per-use for the products
            the plan does not hold (see `VisibilityTarget.funding`). Only ever set because a caller asked: without it a
            product off the plan is refused `403` as not on the plan.
    """

    domain: str
    label: str | Unset = UNSET
    brand: str | Unset = UNSET
    category: str | Unset = UNSET
    market: str | Unset = UNSET
    kinds: list[VisibilityAuditKind] | Unset = UNSET
    cadence_days: int | Unset = UNSET
    funding: VisibilityTargetRequestFunding | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        label = self.label

        brand = self.brand

        category = self.category

        market = self.market

        kinds: list[str] | Unset = UNSET
        if not isinstance(self.kinds, Unset):
            kinds = []
            for kinds_item_data in self.kinds:
                kinds_item = kinds_item_data.value
                kinds.append(kinds_item)

        cadence_days = self.cadence_days

        funding: str | Unset = UNSET
        if not isinstance(self.funding, Unset):
            funding = self.funding.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label
        if brand is not UNSET:
            field_dict["brand"] = brand
        if category is not UNSET:
            field_dict["category"] = category
        if market is not UNSET:
            field_dict["market"] = market
        if kinds is not UNSET:
            field_dict["kinds"] = kinds
        if cadence_days is not UNSET:
            field_dict["cadence_days"] = cadence_days
        if funding is not UNSET:
            field_dict["funding"] = funding

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        label = d.pop("label", UNSET)

        brand = d.pop("brand", UNSET)

        category = d.pop("category", UNSET)

        market = d.pop("market", UNSET)

        _kinds = d.pop("kinds", UNSET)
        kinds: list[VisibilityAuditKind] | Unset = UNSET
        if _kinds is not UNSET:
            kinds = []
            for kinds_item_data in _kinds:
                kinds_item = VisibilityAuditKind(kinds_item_data)

                kinds.append(kinds_item)

        cadence_days = d.pop("cadence_days", UNSET)

        _funding = d.pop("funding", UNSET)
        funding: VisibilityTargetRequestFunding | Unset
        if isinstance(_funding, Unset):
            funding = UNSET
        else:
            funding = VisibilityTargetRequestFunding(_funding)

        visibility_target_request = cls(
            domain=domain,
            label=label,
            brand=brand,
            category=category,
            market=market,
            kinds=kinds,
            cadence_days=cadence_days,
            funding=funding,
        )

        visibility_target_request.additional_properties = d
        return visibility_target_request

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
