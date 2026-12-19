from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_migration_fit_shortfall_type_0_resource import SiteMigrationFitShortfallType0Resource
from ..models.site_migration_fit_shortfall_type_0_unit import SiteMigrationFitShortfallType0Unit
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_migration_fit_shortfall_type_0_plan_type_0 import SiteMigrationFitShortfallType0PlanType0
    from ..models.site_migration_fit_shortfall_type_0_storage_type_0 import SiteMigrationFitShortfallType0StorageType0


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
            plan (None | SiteMigrationFitShortfallType0PlanType0): The cheapest on-sale plan of the site's product line (and
                of its application, for an app plan) that holds the move, or `null` when none does.
            storage (None | SiteMigrationFitShortfallType0StorageType0 | Unset): r26: when no plan holds the move, the extra
                storage that does: `count` packs of `gb` GB (`code` is the pack's add-on code). `null` when a plan is named, or
                packs are not on sale to the org, or the site's disk is not a limit a pack raises.
    """

    resource: SiteMigrationFitShortfallType0Resource
    unit: SiteMigrationFitShortfallType0Unit
    needed: int
    free: int
    plan: None | SiteMigrationFitShortfallType0PlanType0
    storage: None | SiteMigrationFitShortfallType0StorageType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_migration_fit_shortfall_type_0_plan_type_0 import SiteMigrationFitShortfallType0PlanType0  # noqa: PLC0415
        from ..models.site_migration_fit_shortfall_type_0_storage_type_0 import (
            SiteMigrationFitShortfallType0StorageType0,  # noqa: PLC0415
        )

        resource = self.resource.value

        unit = self.unit.value

        needed = self.needed

        free = self.free

        plan: dict[str, Any] | None
        if isinstance(self.plan, SiteMigrationFitShortfallType0PlanType0):
            plan = self.plan.to_dict()
        else:
            plan = self.plan

        storage: dict[str, Any] | None | Unset
        if isinstance(self.storage, Unset):
            storage = UNSET
        elif isinstance(self.storage, SiteMigrationFitShortfallType0StorageType0):
            storage = self.storage.to_dict()
        else:
            storage = self.storage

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
        if storage is not UNSET:
            field_dict["storage"] = storage

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_migration_fit_shortfall_type_0_plan_type_0 import SiteMigrationFitShortfallType0PlanType0  # noqa: PLC0415
        from ..models.site_migration_fit_shortfall_type_0_storage_type_0 import (
            SiteMigrationFitShortfallType0StorageType0,  # noqa: PLC0415
        )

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

        def _parse_storage(data: object) -> None | SiteMigrationFitShortfallType0StorageType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                storage_type_0 = SiteMigrationFitShortfallType0StorageType0.from_dict(data)

                return storage_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMigrationFitShortfallType0StorageType0 | Unset, data)

        storage = _parse_storage(d.pop("storage", UNSET))

        site_migration_fit_shortfall_type_0 = cls(
            resource=resource,
            unit=unit,
            needed=needed,
            free=free,
            plan=plan,
            storage=storage,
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
