from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_migration_fit_shortfall_type_0_resource import SiteMigrationFitShortfallType0Resource
from ..models.site_migration_fit_shortfall_type_0_unit import SiteMigrationFitShortfallType0Unit

if TYPE_CHECKING:
    from ..models.site_migration_fit_shortfall_type_0_plan_type_0 import SiteMigrationFitShortfallType0PlanType0


T = TypeVar("T", bound="SiteMigrationFitShortfallType0")


@_attrs_define
class SiteMigrationFitShortfallType0:
    """Set only when the move was refused because the site's plan is too small for it (`status_reason` `insufficient_disk`
    or `insufficient_inodes`), checked before anything is written to the site. `null` on every other job.

        Attributes:
            resource (SiteMigrationFitShortfallType0Resource):
            unit (SiteMigrationFitShortfallType0Unit): `MB` for `disk`, `files` (files and folders) for `inodes`.
            needed (int): What the moved site takes, in `unit`.
            free (int): What the site has room for, in `unit`.
            plan (None | SiteMigrationFitShortfallType0PlanType0): The cheapest on-sale plan of the site's product line that
                holds the move, or `null` when none does.
    """

    resource: SiteMigrationFitShortfallType0Resource
    unit: SiteMigrationFitShortfallType0Unit
    needed: int
    free: int
    plan: None | SiteMigrationFitShortfallType0PlanType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_migration_fit_shortfall_type_0_plan_type_0 import SiteMigrationFitShortfallType0PlanType0  # noqa: PLC0415

        resource = self.resource.value

        unit = self.unit.value

        needed = self.needed

        free = self.free

        plan: dict[str, Any] | None
        if isinstance(self.plan, SiteMigrationFitShortfallType0PlanType0):
            plan = self.plan.to_dict()
        else:
            plan = self.plan

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "resource": resource,
                "unit": unit,
                "needed": needed,
                "free": free,
                "plan": plan,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_migration_fit_shortfall_type_0_plan_type_0 import SiteMigrationFitShortfallType0PlanType0  # noqa: PLC0415

        d = dict(src_dict)
        resource = SiteMigrationFitShortfallType0Resource(d.pop("resource"))

        unit = SiteMigrationFitShortfallType0Unit(d.pop("unit"))

        needed = d.pop("needed")

        free = d.pop("free")

        def _parse_plan(data: object) -> None | SiteMigrationFitShortfallType0PlanType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                plan_type_0 = SiteMigrationFitShortfallType0PlanType0.from_dict(data)

                return plan_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMigrationFitShortfallType0PlanType0, data)

        plan = _parse_plan(d.pop("plan"))

        site_migration_fit_shortfall_type_0 = cls(
            resource=resource,
            unit=unit,
            needed=needed,
            free=free,
            plan=plan,
        )

        site_migration_fit_shortfall_type_0.additional_properties = d
        return site_migration_fit_shortfall_type_0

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
