from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_scheduled_task_list_kinds_item import SiteScheduledTaskListKindsItem
from ..models.site_scheduled_task_list_unavailable_reason import SiteScheduledTaskListUnavailableReason

if TYPE_CHECKING:
    from ..models.site_scheduled_task import SiteScheduledTask
    from ..models.site_scheduled_task_list_app_tasks_item import SiteScheduledTaskListAppTasksItem
    from ..models.vendor_allowance import VendorAllowance


T = TypeVar("T", bound="SiteScheduledTaskList")


@_attrs_define
class SiteScheduledTaskList:
    """A site's scheduled tasks and the limits behind `can_create`.

    Attributes:
        data (list[SiteScheduledTask]):
        limit (VendorAllowance): The **effective** ceiling on one site service, after the vendor package's allowance and
            the quantity the customer actually bought have been reconciled: the lower of the two, with either side being
            unlimited yielding to the other. Distinct from `HostingAllowance`, which reports what the package advertises —
            this reports what the customer may use, and the two differ whenever a plan sells less than the package template
            happens to permit.
        permitted (bool): Whether this site may have scheduled tasks at all: the plan includes them AND the account is a
            paying one (trials and unpaid accounts are refused, s1014 row 85).
        unavailable_reason (SiteScheduledTaskListUnavailableReason): Why `permitted` is false. `plan` = the plan
            excludes scheduled tasks; `not_paying` = a trial or an account with no payment yet (create, enable and run now
            answer `422` with `refusal.cron.paidOnly`; existing jobs are written off on the server until the account pays,
            never deleted). Only the tasks the customer adds are refused: the task the site's app needs, which the platform
            sets up, keeps running on a trial. Empty when permitted.
        can_create (bool): `permitted`, and both the site and the account have room.
        used (int): Managed tasks on this site.
        limit_per_site (int):  Example: 20.
        limit_per_org (int):  Example: 500.
        used_in_org (int):
        kinds (list[SiteScheduledTaskListKindsItem]): What this site may run.
        min_interval_minutes (int):  Example: 5.
        app_tasks (list[SiteScheduledTaskListAppTasksItem]): The tasks the platform set up for the site's app (e.g.
            WordPress's scheduler), read-only, one five-field UTC schedule each. They run on a trial too (owner A265), so
            they are listed whether or not `permitted` is true. Empty when there are none or the server could not be read.
        app_tasks_last_ran_at (datetime.datetime | None): When one of `app_tasks` last ran (stamped by the task itself
            on the server), or null when it has not been recorded yet.
    """

    data: list[SiteScheduledTask]
    limit: VendorAllowance
    permitted: bool
    unavailable_reason: SiteScheduledTaskListUnavailableReason
    can_create: bool
    used: int
    limit_per_site: int
    limit_per_org: int
    used_in_org: int
    kinds: list[SiteScheduledTaskListKindsItem]
    min_interval_minutes: int
    app_tasks: list[SiteScheduledTaskListAppTasksItem]
    app_tasks_last_ran_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        limit = self.limit.to_dict()

        permitted = self.permitted

        unavailable_reason = self.unavailable_reason.value

        can_create = self.can_create

        used = self.used

        limit_per_site = self.limit_per_site

        limit_per_org = self.limit_per_org

        used_in_org = self.used_in_org

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        min_interval_minutes = self.min_interval_minutes

        app_tasks = []
        for app_tasks_item_data in self.app_tasks:
            app_tasks_item = app_tasks_item_data.to_dict()
            app_tasks.append(app_tasks_item)

        app_tasks_last_ran_at: None | str
        if isinstance(self.app_tasks_last_ran_at, datetime.datetime):
            app_tasks_last_ran_at = self.app_tasks_last_ran_at.isoformat()
        else:
            app_tasks_last_ran_at = self.app_tasks_last_ran_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "limit": limit,
                "permitted": permitted,
                "unavailable_reason": unavailable_reason,
                "can_create": can_create,
                "used": used,
                "limit_per_site": limit_per_site,
                "limit_per_org": limit_per_org,
                "used_in_org": used_in_org,
                "kinds": kinds,
                "min_interval_minutes": min_interval_minutes,
                "app_tasks": app_tasks,
                "app_tasks_last_ran_at": app_tasks_last_ran_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_scheduled_task import SiteScheduledTask  # noqa: PLC0415
        from ..models.site_scheduled_task_list_app_tasks_item import SiteScheduledTaskListAppTasksItem  # noqa: PLC0415
        from ..models.vendor_allowance import VendorAllowance  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteScheduledTask.from_dict(data_item_data)

            data.append(data_item)

        limit = VendorAllowance.from_dict(d.pop("limit"))

        permitted = d.pop("permitted")

        unavailable_reason = SiteScheduledTaskListUnavailableReason(d.pop("unavailable_reason"))

        can_create = d.pop("can_create")

        used = d.pop("used")

        limit_per_site = d.pop("limit_per_site")

        limit_per_org = d.pop("limit_per_org")

        used_in_org = d.pop("used_in_org")

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = SiteScheduledTaskListKindsItem(kinds_item_data)

            kinds.append(kinds_item)

        min_interval_minutes = d.pop("min_interval_minutes")

        app_tasks = []
        _app_tasks = d.pop("app_tasks")
        for app_tasks_item_data in _app_tasks:
            app_tasks_item = SiteScheduledTaskListAppTasksItem.from_dict(app_tasks_item_data)

            app_tasks.append(app_tasks_item)

        def _parse_app_tasks_last_ran_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                app_tasks_last_ran_at_type_0 = datetime.datetime.fromisoformat(data)

                return app_tasks_last_ran_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        app_tasks_last_ran_at = _parse_app_tasks_last_ran_at(d.pop("app_tasks_last_ran_at"))

        site_scheduled_task_list = cls(
            data=data,
            limit=limit,
            permitted=permitted,
            unavailable_reason=unavailable_reason,
            can_create=can_create,
            used=used,
            limit_per_site=limit_per_site,
            limit_per_org=limit_per_org,
            used_in_org=used_in_org,
            kinds=kinds,
            min_interval_minutes=min_interval_minutes,
            app_tasks=app_tasks,
            app_tasks_last_ran_at=app_tasks_last_ran_at,
        )

        return site_scheduled_task_list
