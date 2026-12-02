from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteStoragePlanSuggestion")


@_attrs_define
class SiteStoragePlanSuggestion:
    """A plan upgrade that gives this site the pack's space for the pack's monthly price or less (the guard that a pack
    never undercuts a plan upgrade).

        Attributes:
            plan_code (str):
            plan_name (str):
            plan_version_id (UUID):
            monthly_delta_minor (int): What the plan costs a month more than the current one, in minor units.
            pack_monthly_minor (int):
            currency (str):
            disk_mb (int): The plan's per-site disk in MB (`-1` = unlimited).
    """

    plan_code: str
    plan_name: str
    plan_version_id: UUID
    monthly_delta_minor: int
    pack_monthly_minor: int
    currency: str
    disk_mb: int

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        plan_version_id = str(self.plan_version_id)

        monthly_delta_minor = self.monthly_delta_minor

        pack_monthly_minor = self.pack_monthly_minor

        currency = self.currency

        disk_mb = self.disk_mb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "plan_version_id": plan_version_id,
                "monthly_delta_minor": monthly_delta_minor,
                "pack_monthly_minor": pack_monthly_minor,
                "currency": currency,
                "disk_mb": disk_mb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        plan_version_id = UUID(d.pop("plan_version_id"))

        monthly_delta_minor = d.pop("monthly_delta_minor")

        pack_monthly_minor = d.pop("pack_monthly_minor")

        currency = d.pop("currency")

        disk_mb = d.pop("disk_mb")

        site_storage_plan_suggestion = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            plan_version_id=plan_version_id,
            monthly_delta_minor=monthly_delta_minor,
            pack_monthly_minor=pack_monthly_minor,
            currency=currency,
            disk_mb=disk_mb,
        )

        return site_storage_plan_suggestion
