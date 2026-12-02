from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_brief_plan import AdsBriefPlan
    from ..models.ads_brief_unlaunch import AdsBriefUnlaunch
    from ..models.ads_launch_brief_networks_item import AdsLaunchBriefNetworksItem
    from ..models.ads_launch_brief_split import AdsLaunchBriefSplit
    from ..models.ads_offering import AdsOffering


T = TypeVar("T", bound="AdsLaunchBrief")


@_attrs_define
class AdsLaunchBrief:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        offering_id (UUID):
        build_id (UUID):
        monthly_budget_minor (int):
        currency (str):
        split (AdsLaunchBriefSplit):
        offering (AdsOffering | Unset):
        build_status (str | Unset):
        domain (str | Unset):
        name (str | Unset):
        objective (str | Unset):
        created_at (datetime.datetime | Unset):
        plans (list[AdsBriefPlan] | Unset):
        can_add (list[str] | Unset):
        unlaunch (AdsBriefUnlaunch | Unset): za-317: a brief's Unlaunch. `status` is empty (launched, or never
            launched), `pausing` (pauses wait for approval, or a launch change is still being applied) or `done` (everything
            the brief launched is paused or gone: the offering's ceiling and currency are free). Nothing is ever deleted;
            the brief, its plans and every change are kept.
        networks (list[AdsLaunchBriefNetworksItem] | Unset):
    """

    id: UUID
    org_id: UUID
    offering_id: UUID
    build_id: UUID
    monthly_budget_minor: int
    currency: str
    split: AdsLaunchBriefSplit
    offering: AdsOffering | Unset = UNSET
    build_status: str | Unset = UNSET
    domain: str | Unset = UNSET
    name: str | Unset = UNSET
    objective: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    plans: list[AdsBriefPlan] | Unset = UNSET
    can_add: list[str] | Unset = UNSET
    unlaunch: AdsBriefUnlaunch | Unset = UNSET
    networks: list[AdsLaunchBriefNetworksItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        offering_id = str(self.offering_id)

        build_id = str(self.build_id)

        monthly_budget_minor = self.monthly_budget_minor

        currency = self.currency

        split = self.split.to_dict()

        offering: dict[str, Any] | Unset = UNSET
        if not isinstance(self.offering, Unset):
            offering = self.offering.to_dict()

        build_status = self.build_status

        domain = self.domain

        name = self.name

        objective = self.objective

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        plans: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.plans, Unset):
            plans = []
            for plans_item_data in self.plans:
                plans_item = plans_item_data.to_dict()
                plans.append(plans_item)

        can_add: list[str] | Unset = UNSET
        if not isinstance(self.can_add, Unset):
            can_add = self.can_add

        unlaunch: dict[str, Any] | Unset = UNSET
        if not isinstance(self.unlaunch, Unset):
            unlaunch = self.unlaunch.to_dict()

        networks: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.networks, Unset):
            networks = []
            for networks_item_data in self.networks:
                networks_item = networks_item_data.to_dict()
                networks.append(networks_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "offering_id": offering_id,
                "build_id": build_id,
                "monthly_budget_minor": monthly_budget_minor,
                "currency": currency,
                "split": split,
            }
        )
        if offering is not UNSET:
            field_dict["offering"] = offering
        if build_status is not UNSET:
            field_dict["build_status"] = build_status
        if domain is not UNSET:
            field_dict["domain"] = domain
        if name is not UNSET:
            field_dict["name"] = name
        if objective is not UNSET:
            field_dict["objective"] = objective
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if plans is not UNSET:
            field_dict["plans"] = plans
        if can_add is not UNSET:
            field_dict["can_add"] = can_add
        if unlaunch is not UNSET:
            field_dict["unlaunch"] = unlaunch
        if networks is not UNSET:
            field_dict["networks"] = networks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_brief_plan import AdsBriefPlan  # noqa: PLC0415
        from ..models.ads_brief_unlaunch import AdsBriefUnlaunch  # noqa: PLC0415
        from ..models.ads_launch_brief_networks_item import AdsLaunchBriefNetworksItem  # noqa: PLC0415
        from ..models.ads_launch_brief_split import AdsLaunchBriefSplit  # noqa: PLC0415
        from ..models.ads_offering import AdsOffering  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        offering_id = UUID(d.pop("offering_id"))

        build_id = UUID(d.pop("build_id"))

        monthly_budget_minor = d.pop("monthly_budget_minor")

        currency = d.pop("currency")

        split = AdsLaunchBriefSplit.from_dict(d.pop("split"))

        _offering = d.pop("offering", UNSET)
        offering: AdsOffering | Unset
        if isinstance(_offering, Unset):
            offering = UNSET
        else:
            offering = AdsOffering.from_dict(_offering)

        build_status = d.pop("build_status", UNSET)

        domain = d.pop("domain", UNSET)

        name = d.pop("name", UNSET)

        objective = d.pop("objective", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _plans = d.pop("plans", UNSET)
        plans: list[AdsBriefPlan] | Unset = UNSET
        if _plans is not UNSET:
            plans = []
            for plans_item_data in _plans:
                plans_item = AdsBriefPlan.from_dict(plans_item_data)

                plans.append(plans_item)

        can_add = cast(list[str], d.pop("can_add", UNSET))

        _unlaunch = d.pop("unlaunch", UNSET)
        unlaunch: AdsBriefUnlaunch | Unset
        if isinstance(_unlaunch, Unset):
            unlaunch = UNSET
        else:
            unlaunch = AdsBriefUnlaunch.from_dict(_unlaunch)

        _networks = d.pop("networks", UNSET)
        networks: list[AdsLaunchBriefNetworksItem] | Unset = UNSET
        if _networks is not UNSET:
            networks = []
            for networks_item_data in _networks:
                networks_item = AdsLaunchBriefNetworksItem.from_dict(networks_item_data)

                networks.append(networks_item)

        ads_launch_brief = cls(
            id=id,
            org_id=org_id,
            offering_id=offering_id,
            build_id=build_id,
            monthly_budget_minor=monthly_budget_minor,
            currency=currency,
            split=split,
            offering=offering,
            build_status=build_status,
            domain=domain,
            name=name,
            objective=objective,
            created_at=created_at,
            plans=plans,
            can_add=can_add,
            unlaunch=unlaunch,
            networks=networks,
        )

        ads_launch_brief.additional_properties = d
        return ads_launch_brief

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
