from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteAllowances")


@_attrs_define
class SiteAllowances:
    """What one site is allowed, where each figure comes from, and what it is actually using (#2271). Three numbers per
    allowance — plan, override, effective — because a console that showed only the effective one could not tell a staff
    member what removing the override would restore. Plus the measured usage, because the question this screen exists to
    answer is *"should I raise this, and to what?"*, which an allowance alone cannot answer.

        Attributes:
            plan_disk_gb (int | None): The disk the site's plan grants, in GB. Null when it states none.
            plan_inodes (int | None): The file-and-directory allowance the plan grants. Null when it states none, which is
                every managed hosting plan — this platform models no inode limit at any level.
            override_disk_gb (int | None): What the override states, or null when it states nothing about disk. ⛔ Null is
                **not** zero: an override may name one allowance and leave the other to the plan.
            override_inodes (int | None): What the override states about files, or null when it states nothing.
            effective_disk_gb (int | None): What is actually applied — the override where it speaks, the plan where it does
                not. This is the figure the box is held to and the customer's Storage card draws.
            effective_inodes (int | None): The same, for files.
            used_disk_gb (int | None): Disk the site is measured to be using, in GB, rounded **up** into the plan's unit. ⛔
                Read through the same reader that backs the downgrade refusal, so this figure and a refusal quoting it can never
                disagree. Null means **nobody has measured this** — never zero. A site whose sampler has not run must not read
                as empty.
            used_inodes (int | None): Files and directories the site is measured to hold. Null means unmeasured, not zero.
                Always null on a vendor-hosted line, which reports no file count at all.
            measured_at (datetime.datetime | None): When that reading was taken, so a stale figure can be shown as stale
                rather than presented as current. Null when the site has no reading that says anything.
            reason (str): Why the override exists. Empty when there is none.
            set_by (str): The staff member who set it. Empty when there is no override.
            overridable (list[str]): Which allowances this site's platform can enforce — `disk_gb` and `inodes` on our own
                fleet, and **empty on every managed hosting line**. A console reads this before offering the control, so an
                input that could do nothing is never rendered (§2.41). Example: ['disk_gb', 'inodes'].
            unsupported_reason (str): A **stable code** the console localises, never prose — why this site's allowances
                cannot be overridden, derived from its deploy target: `vendor_hosted` (a resold package), `static_edge` (a
                static edge host such as Cloudflare Pages or GitHub Pages), `own_compute` (a dedicated server), `panel_hosted`
                (a control-panel subscription), `external` (hosted outside the platform), `fleet_unsupported` (our fleet, on a
                box that cannot apply a per-site ceiling) or `not_supported`. Empty when it can. Example: static_edge.
            deploy_target (str): The site's deploy target (a `DeployTarget` value, or empty for the legacy fleet), so the
                console can name the platform in its own staff labels. Example: cf_pages.
    """

    plan_disk_gb: int | None
    plan_inodes: int | None
    override_disk_gb: int | None
    override_inodes: int | None
    effective_disk_gb: int | None
    effective_inodes: int | None
    used_disk_gb: int | None
    used_inodes: int | None
    measured_at: datetime.datetime | None
    reason: str
    set_by: str
    overridable: list[str]
    unsupported_reason: str
    deploy_target: str

    def to_dict(self) -> dict[str, Any]:
        plan_disk_gb: int | None
        plan_disk_gb = self.plan_disk_gb

        plan_inodes: int | None
        plan_inodes = self.plan_inodes

        override_disk_gb: int | None
        override_disk_gb = self.override_disk_gb

        override_inodes: int | None
        override_inodes = self.override_inodes

        effective_disk_gb: int | None
        effective_disk_gb = self.effective_disk_gb

        effective_inodes: int | None
        effective_inodes = self.effective_inodes

        used_disk_gb: int | None
        used_disk_gb = self.used_disk_gb

        used_inodes: int | None
        used_inodes = self.used_inodes

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        reason = self.reason

        set_by = self.set_by

        overridable = self.overridable

        unsupported_reason = self.unsupported_reason

        deploy_target = self.deploy_target

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_disk_gb": plan_disk_gb,
                "plan_inodes": plan_inodes,
                "override_disk_gb": override_disk_gb,
                "override_inodes": override_inodes,
                "effective_disk_gb": effective_disk_gb,
                "effective_inodes": effective_inodes,
                "used_disk_gb": used_disk_gb,
                "used_inodes": used_inodes,
                "measured_at": measured_at,
                "reason": reason,
                "set_by": set_by,
                "overridable": overridable,
                "unsupported_reason": unsupported_reason,
                "deploy_target": deploy_target,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_plan_disk_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        plan_disk_gb = _parse_plan_disk_gb(d.pop("plan_disk_gb"))

        def _parse_plan_inodes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        plan_inodes = _parse_plan_inodes(d.pop("plan_inodes"))

        def _parse_override_disk_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        override_disk_gb = _parse_override_disk_gb(d.pop("override_disk_gb"))

        def _parse_override_inodes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        override_inodes = _parse_override_inodes(d.pop("override_inodes"))

        def _parse_effective_disk_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        effective_disk_gb = _parse_effective_disk_gb(d.pop("effective_disk_gb"))

        def _parse_effective_inodes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        effective_inodes = _parse_effective_inodes(d.pop("effective_inodes"))

        def _parse_used_disk_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used_disk_gb = _parse_used_disk_gb(d.pop("used_disk_gb"))

        def _parse_used_inodes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used_inodes = _parse_used_inodes(d.pop("used_inodes"))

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

        reason = d.pop("reason")

        set_by = d.pop("set_by")

        overridable = cast(list[str], d.pop("overridable"))

        unsupported_reason = d.pop("unsupported_reason")

        deploy_target = d.pop("deploy_target")

        site_allowances = cls(
            plan_disk_gb=plan_disk_gb,
            plan_inodes=plan_inodes,
            override_disk_gb=override_disk_gb,
            override_inodes=override_inodes,
            effective_disk_gb=effective_disk_gb,
            effective_inodes=effective_inodes,
            used_disk_gb=used_disk_gb,
            used_inodes=used_inodes,
            measured_at=measured_at,
            reason=reason,
            set_by=set_by,
            overridable=overridable,
            unsupported_reason=unsupported_reason,
            deploy_target=deploy_target,
        )

        return site_allowances
