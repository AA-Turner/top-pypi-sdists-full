from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_footprint_overview_accounts import AdminFootprintOverviewAccounts
    from ..models.admin_footprint_overview_issue_queue import AdminFootprintOverviewIssueQueue
    from ..models.admin_footprint_overview_last_24h import AdminFootprintOverviewLast24H
    from ..models.admin_footprint_overview_platform_issues import AdminFootprintOverviewPlatformIssues
    from ..models.admin_footprint_overview_queue import AdminFootprintOverviewQueue
    from ..models.admin_footprint_overview_stats_30d import AdminFootprintOverviewStats30D


T = TypeVar("T", bound="AdminFootprintOverview")


@_attrs_define
class AdminFootprintOverview:
    """
    Attributes:
        queue (AdminFootprintOverviewQueue):
        last_24h (AdminFootprintOverviewLast24H):
        public_daily_ceiling (int):
        recommend_zinn_seo (bool): Whether the engine's `FOOTPRINT_RECOMMEND_ZINN_SEO` setting is on.
        public_check_enabled (bool): Whether the engine's `FOOTPRINT_PUBLIC_CHECK_ENABLED` setting is on.
        stats_30d (AdminFootprintOverviewStats30D): What the checker did in thirty days. Computed at most every ten
            minutes.
        issue_queue (AdminFootprintOverviewIssueQueue): The fleet queue — one row per finding that is ours to fix, with
            what staff decided and how many customers and sites show it in their latest check today.
        platform_issues (AdminFootprintOverviewPlatformIssues): Findings that are ours to fix, from each organisation's
            latest finished check only — so a fixed one leaves the list by itself on the next check. `total` is every open
            issue, not only those listed.
        accounts (AdminFootprintOverviewAccounts):
    """

    queue: AdminFootprintOverviewQueue
    last_24h: AdminFootprintOverviewLast24H
    public_daily_ceiling: int
    recommend_zinn_seo: bool
    public_check_enabled: bool
    stats_30d: AdminFootprintOverviewStats30D
    issue_queue: AdminFootprintOverviewIssueQueue
    platform_issues: AdminFootprintOverviewPlatformIssues
    accounts: AdminFootprintOverviewAccounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        queue = self.queue.to_dict()

        last_24h = self.last_24h.to_dict()

        public_daily_ceiling = self.public_daily_ceiling

        recommend_zinn_seo = self.recommend_zinn_seo

        public_check_enabled = self.public_check_enabled

        stats_30d = self.stats_30d.to_dict()

        issue_queue = self.issue_queue.to_dict()

        platform_issues = self.platform_issues.to_dict()

        accounts = self.accounts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "queue": queue,
                "last_24h": last_24h,
                "public_daily_ceiling": public_daily_ceiling,
                "recommend_zinn_seo": recommend_zinn_seo,
                "public_check_enabled": public_check_enabled,
                "stats_30d": stats_30d,
                "issue_queue": issue_queue,
                "platform_issues": platform_issues,
                "accounts": accounts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_footprint_overview_accounts import AdminFootprintOverviewAccounts  # noqa: PLC0415
        from ..models.admin_footprint_overview_issue_queue import AdminFootprintOverviewIssueQueue  # noqa: PLC0415
        from ..models.admin_footprint_overview_last_24h import AdminFootprintOverviewLast24H  # noqa: PLC0415
        from ..models.admin_footprint_overview_platform_issues import AdminFootprintOverviewPlatformIssues  # noqa: PLC0415
        from ..models.admin_footprint_overview_queue import AdminFootprintOverviewQueue  # noqa: PLC0415
        from ..models.admin_footprint_overview_stats_30d import AdminFootprintOverviewStats30D  # noqa: PLC0415

        d = dict(src_dict)
        queue = AdminFootprintOverviewQueue.from_dict(d.pop("queue"))

        last_24h = AdminFootprintOverviewLast24H.from_dict(d.pop("last_24h"))

        public_daily_ceiling = d.pop("public_daily_ceiling")

        recommend_zinn_seo = d.pop("recommend_zinn_seo")

        public_check_enabled = d.pop("public_check_enabled")

        stats_30d = AdminFootprintOverviewStats30D.from_dict(d.pop("stats_30d"))

        issue_queue = AdminFootprintOverviewIssueQueue.from_dict(d.pop("issue_queue"))

        platform_issues = AdminFootprintOverviewPlatformIssues.from_dict(d.pop("platform_issues"))

        accounts = AdminFootprintOverviewAccounts.from_dict(d.pop("accounts"))

        admin_footprint_overview = cls(
            queue=queue,
            last_24h=last_24h,
            public_daily_ceiling=public_daily_ceiling,
            recommend_zinn_seo=recommend_zinn_seo,
            public_check_enabled=public_check_enabled,
            stats_30d=stats_30d,
            issue_queue=issue_queue,
            platform_issues=platform_issues,
            accounts=accounts,
        )

        admin_footprint_overview.additional_properties = d
        return admin_footprint_overview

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
