from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.line_ledger_row_limit_model import LineLedgerRowLimitModel

if TYPE_CHECKING:
    from ..models.ledger_plan import LedgerPlan


T = TypeVar("T", bound="LineLedgerRow")


@_attrs_define
class LineLedgerRow:
    """
    Attributes:
        code (str):
        name (str):
        description (str):
        is_active (bool):
        internal (bool):
        trial_eligible (bool):
        plans (list[LedgerPlan]):
        deploy_labels (list[str]): Every distinct place this line's plans deploy to. A LIST, not one value: `cloud`
            legitimately spans a VPS and a managed cloud server, and a line forced to report one target would have to pick —
            which is how a screen comes to state something no row says.
        monthly_from_minor (int | None):
        monthly_to_minor (int | None):
        active_count (int):
        plans_with_cost (int): How many of the line's plans have a cost on file. Reported rather than hidden: it is what
            tells a reader how much of the line the margin column speaks for.
        active_scope (str): The instrument that produced `active_count` — the DB alias and the statuses counted. A
            cross-tenant count with no stated scope is indistinguishable from an RLS artefact, which has been mistaken for a
            measurement three times on this project.
        limit_model (LineLedgerRowLimitModel): Which limit model this line's allowances follow — owner ruling
            2026-08-16. Two live in one catalogue and the difference is invisible without this field. `per_site`: the plan
            grants SITE SLOTS only, and disk/bandwidth/inodes are per-site resources bought separately (the PBN line).
            `package`: the limits are properties of the vendor package type, enforced by the hosting platform, not by us.
            `plan`: our own fleet, where the plan's own grants are what a quota is set from.
    """

    code: str
    name: str
    description: str
    is_active: bool
    internal: bool
    trial_eligible: bool
    plans: list[LedgerPlan]
    deploy_labels: list[str]
    monthly_from_minor: int | None
    monthly_to_minor: int | None
    active_count: int
    plans_with_cost: int
    active_scope: str
    limit_model: LineLedgerRowLimitModel
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        description = self.description

        is_active = self.is_active

        internal = self.internal

        trial_eligible = self.trial_eligible

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        deploy_labels = self.deploy_labels

        monthly_from_minor: int | None
        monthly_from_minor = self.monthly_from_minor

        monthly_to_minor: int | None
        monthly_to_minor = self.monthly_to_minor

        active_count = self.active_count

        plans_with_cost = self.plans_with_cost

        active_scope = self.active_scope

        limit_model = self.limit_model.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "description": description,
                "is_active": is_active,
                "internal": internal,
                "trial_eligible": trial_eligible,
                "plans": plans,
                "deploy_labels": deploy_labels,
                "monthly_from_minor": monthly_from_minor,
                "monthly_to_minor": monthly_to_minor,
                "active_count": active_count,
                "plans_with_cost": plans_with_cost,
                "active_scope": active_scope,
                "limit_model": limit_model,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ledger_plan import LedgerPlan  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        description = d.pop("description")

        is_active = d.pop("is_active")

        internal = d.pop("internal")

        trial_eligible = d.pop("trial_eligible")

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = LedgerPlan.from_dict(plans_item_data)

            plans.append(plans_item)

        deploy_labels = cast(list[str], d.pop("deploy_labels"))

        def _parse_monthly_from_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_from_minor = _parse_monthly_from_minor(d.pop("monthly_from_minor"))

        def _parse_monthly_to_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_to_minor = _parse_monthly_to_minor(d.pop("monthly_to_minor"))

        active_count = d.pop("active_count")

        plans_with_cost = d.pop("plans_with_cost")

        active_scope = d.pop("active_scope")

        limit_model = LineLedgerRowLimitModel(d.pop("limit_model"))

        line_ledger_row = cls(
            code=code,
            name=name,
            description=description,
            is_active=is_active,
            internal=internal,
            trial_eligible=trial_eligible,
            plans=plans,
            deploy_labels=deploy_labels,
            monthly_from_minor=monthly_from_minor,
            monthly_to_minor=monthly_to_minor,
            active_count=active_count,
            plans_with_cost=plans_with_cost,
            active_scope=active_scope,
            limit_model=limit_model,
        )

        line_ledger_row.additional_properties = d
        return line_ledger_row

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
