from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.word_press_snapshot_health_status import WordPressSnapshotHealthStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.word_press_health_finding import WordPressHealthFinding


T = TypeVar("T", bound="WordPressSnapshot")


@_attrs_define
class WordPressSnapshot:
    """What the last collection found, and when. `collected_at` is not decoration: the manager renders the age beside every
    figure, so a stale answer is visibly stale rather than quietly wrong.

        Attributes:
            collected_at (datetime.datetime):
            installed (bool | None): ⛔⛔ **Tri-state.** Null is *"no collection has ever succeeded for this site"*; `false`
                is the affirmative, actionable claim *"we looked and there is no WordPress here"*. Collapsing them is a defect
                that was measured on a real run: five of five sites reported *not installed* with `collect_error_code` sitting
                beside them saying the read had failed.
            core_version (str):
            core_update_version (str):
            core_is_latest (bool | None): ⛔ **Tri-state.** Null means the platform did not say, which is not "out of date".
            is_multisite (bool):
            plugin_count (int):
            plugin_active_count (int):
            plugin_update_count (int):
            theme_count (int):
            theme_update_count (int):
            active_theme (str):
            admin_count (int):
            inodes_used (int | None):
            inodes_limit (int | None):
            collect_error_code (str): Blank on a clean collection. `no_surface` / `unsupported` / `vendor`. ⛔ A failed
                collection keeps the previous figures and records this beside them — the row is what we last knew, not a blank.
            health_status (WordPressSnapshotHealthStatus): ⛔⛔ **Three states, and the empty string is *not yet checked*.** A
                client MUST render it as such and never as a pass: until 2026-09-03 nothing on this platform ever collected a
                site on a schedule, so 56 of 59 production sites sat at this value permanently — which is the defect the daily
                `zinn-wordpress-health` sweep exists to end.

                ⛔ A pending core or component update does **not** make a site `unhealthy`. Those are counted in their own fields
                and filtered on separately; a verdict that went red every time a plugin shipped a release would be red always
                and read by nobody. `unhealthy` means at least one CRITICAL finding: the site does not answer, its certificate
                does not work, its database is unreachable, or a component has a published advisory against the exact version
                installed.
            health_checked_at (datetime.datetime | None): When the verdict was computed. ⛔ **Distinct from `collected_at`**,
                and null even on rows that have figures: a snapshot written before health assessment shipped has a collection
                date and no verdict, and rendering the first as the age of the second dates an assessment that was never made.
            health_findings (list[WordPressHealthFinding]): Every finding, both severities, in the order they were produced.
                ⛔ `code` is a machine code and never a sentence — the client renders it through its own catalogue in the
                reader's language (§2.19). ⭐ Warnings appear here on a site whose `health_status` is `healthy`; that is not a
                contradiction, it is the point.
            database_ok (bool | None): WordPress's own database integrity check. ⛔⛔ **Tri-state, and null is the common
                case.** Null is *"this site's platform does not permit the check"* — most vendor packages do not sell
                `manageWpDatabase` — which is a different sentence from `false` (*"the database is unreachable"*). Rendering the
                first as the second puts a critical badge on thousands of healthy sites.
            core_files_modified (int | None): How many WordPress core files differ from the official checksums. ⛔ Null is
                *not assessed*; `0` is an affirmative clean answer, and they are not the same thing.
            vulnerable_component_count (int | None): Installed plugins and themes with a published advisory against **the
                version installed here**. Null when the feed was not consulted.
            vulnerability_worst_severity (str): The worst severity among those advisories, or `""`.
            vulnerability_unchecked_count (int | None): Components the advisory feed could not speak for — every bespoke
                plugin, every premium plugin with no public listing. ⛔ Surfaced rather than hidden: **unknown is not clean**,
                and a vulnerable count that omits the unknowns reads as a complete answer.
            platform_plugin_version (str): The version of the Zinn® platform plugin installed on the site, or `""` when it
                is not present.
            platform_plugin_expected (str): The version this build of the platform ships. ⛔ Blank when the running image did
                not ship the plugin at all, in which case **no comparison is made** — otherwise every site in the estate would
                report the plugin as outdated because of how the image was built.
            hardening_passed (int | None | Unset): P3-073: how many Security card measures were in place at the last read of
                the site's card. `null` = never read, which is not the same as `0`.
            hardening_total (int | None | Unset): How many measures the Security card checked at that read; `null` = never
                read.
            hardening_fixable (int | None | Unset): How many more the one-click fixes could still apply; `null` = never
                read.
            hardening_read_at (datetime.datetime | None | Unset): When the Security card was last read; `null` = never.
    """

    collected_at: datetime.datetime
    installed: bool | None
    core_version: str
    core_update_version: str
    core_is_latest: bool | None
    is_multisite: bool
    plugin_count: int
    plugin_active_count: int
    plugin_update_count: int
    theme_count: int
    theme_update_count: int
    active_theme: str
    admin_count: int
    inodes_used: int | None
    inodes_limit: int | None
    collect_error_code: str
    health_status: WordPressSnapshotHealthStatus
    health_checked_at: datetime.datetime | None
    health_findings: list[WordPressHealthFinding]
    database_ok: bool | None
    core_files_modified: int | None
    vulnerable_component_count: int | None
    vulnerability_worst_severity: str
    vulnerability_unchecked_count: int | None
    platform_plugin_version: str
    platform_plugin_expected: str
    hardening_passed: int | None | Unset = UNSET
    hardening_total: int | None | Unset = UNSET
    hardening_fixable: int | None | Unset = UNSET
    hardening_read_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        collected_at = self.collected_at.isoformat()

        installed: bool | None
        installed = self.installed

        core_version = self.core_version

        core_update_version = self.core_update_version

        core_is_latest: bool | None
        core_is_latest = self.core_is_latest

        is_multisite = self.is_multisite

        plugin_count = self.plugin_count

        plugin_active_count = self.plugin_active_count

        plugin_update_count = self.plugin_update_count

        theme_count = self.theme_count

        theme_update_count = self.theme_update_count

        active_theme = self.active_theme

        admin_count = self.admin_count

        inodes_used: int | None
        inodes_used = self.inodes_used

        inodes_limit: int | None
        inodes_limit = self.inodes_limit

        collect_error_code = self.collect_error_code

        health_status = self.health_status.value

        health_checked_at: None | str
        if isinstance(self.health_checked_at, datetime.datetime):
            health_checked_at = self.health_checked_at.isoformat()
        else:
            health_checked_at = self.health_checked_at

        health_findings = []
        for health_findings_item_data in self.health_findings:
            health_findings_item = health_findings_item_data.to_dict()
            health_findings.append(health_findings_item)

        database_ok: bool | None
        database_ok = self.database_ok

        core_files_modified: int | None
        core_files_modified = self.core_files_modified

        vulnerable_component_count: int | None
        vulnerable_component_count = self.vulnerable_component_count

        vulnerability_worst_severity = self.vulnerability_worst_severity

        vulnerability_unchecked_count: int | None
        vulnerability_unchecked_count = self.vulnerability_unchecked_count

        platform_plugin_version = self.platform_plugin_version

        platform_plugin_expected = self.platform_plugin_expected

        hardening_passed: int | None | Unset
        if isinstance(self.hardening_passed, Unset):
            hardening_passed = UNSET
        else:
            hardening_passed = self.hardening_passed

        hardening_total: int | None | Unset
        if isinstance(self.hardening_total, Unset):
            hardening_total = UNSET
        else:
            hardening_total = self.hardening_total

        hardening_fixable: int | None | Unset
        if isinstance(self.hardening_fixable, Unset):
            hardening_fixable = UNSET
        else:
            hardening_fixable = self.hardening_fixable

        hardening_read_at: None | str | Unset
        if isinstance(self.hardening_read_at, Unset):
            hardening_read_at = UNSET
        elif isinstance(self.hardening_read_at, datetime.datetime):
            hardening_read_at = self.hardening_read_at.isoformat()
        else:
            hardening_read_at = self.hardening_read_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "collected_at": collected_at,
                "installed": installed,
                "core_version": core_version,
                "core_update_version": core_update_version,
                "core_is_latest": core_is_latest,
                "is_multisite": is_multisite,
                "plugin_count": plugin_count,
                "plugin_active_count": plugin_active_count,
                "plugin_update_count": plugin_update_count,
                "theme_count": theme_count,
                "theme_update_count": theme_update_count,
                "active_theme": active_theme,
                "admin_count": admin_count,
                "inodes_used": inodes_used,
                "inodes_limit": inodes_limit,
                "collect_error_code": collect_error_code,
                "health_status": health_status,
                "health_checked_at": health_checked_at,
                "health_findings": health_findings,
                "database_ok": database_ok,
                "core_files_modified": core_files_modified,
                "vulnerable_component_count": vulnerable_component_count,
                "vulnerability_worst_severity": vulnerability_worst_severity,
                "vulnerability_unchecked_count": vulnerability_unchecked_count,
                "platform_plugin_version": platform_plugin_version,
                "platform_plugin_expected": platform_plugin_expected,
            }
        )
        if hardening_passed is not UNSET:
            field_dict["hardening_passed"] = hardening_passed
        if hardening_total is not UNSET:
            field_dict["hardening_total"] = hardening_total
        if hardening_fixable is not UNSET:
            field_dict["hardening_fixable"] = hardening_fixable
        if hardening_read_at is not UNSET:
            field_dict["hardening_read_at"] = hardening_read_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_health_finding import WordPressHealthFinding  # noqa: PLC0415

        d = dict(src_dict)
        collected_at = datetime.datetime.fromisoformat(d.pop("collected_at"))

        def _parse_installed(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        installed = _parse_installed(d.pop("installed"))

        core_version = d.pop("core_version")

        core_update_version = d.pop("core_update_version")

        def _parse_core_is_latest(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        core_is_latest = _parse_core_is_latest(d.pop("core_is_latest"))

        is_multisite = d.pop("is_multisite")

        plugin_count = d.pop("plugin_count")

        plugin_active_count = d.pop("plugin_active_count")

        plugin_update_count = d.pop("plugin_update_count")

        theme_count = d.pop("theme_count")

        theme_update_count = d.pop("theme_update_count")

        active_theme = d.pop("active_theme")

        admin_count = d.pop("admin_count")

        def _parse_inodes_used(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        inodes_used = _parse_inodes_used(d.pop("inodes_used"))

        def _parse_inodes_limit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        inodes_limit = _parse_inodes_limit(d.pop("inodes_limit"))

        collect_error_code = d.pop("collect_error_code")

        health_status = WordPressSnapshotHealthStatus(d.pop("health_status"))

        def _parse_health_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                health_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return health_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        health_checked_at = _parse_health_checked_at(d.pop("health_checked_at"))

        health_findings = []
        _health_findings = d.pop("health_findings")
        for health_findings_item_data in _health_findings:
            health_findings_item = WordPressHealthFinding.from_dict(health_findings_item_data)

            health_findings.append(health_findings_item)

        def _parse_database_ok(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        database_ok = _parse_database_ok(d.pop("database_ok"))

        def _parse_core_files_modified(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        core_files_modified = _parse_core_files_modified(d.pop("core_files_modified"))

        def _parse_vulnerable_component_count(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vulnerable_component_count = _parse_vulnerable_component_count(d.pop("vulnerable_component_count"))

        vulnerability_worst_severity = d.pop("vulnerability_worst_severity")

        def _parse_vulnerability_unchecked_count(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vulnerability_unchecked_count = _parse_vulnerability_unchecked_count(d.pop("vulnerability_unchecked_count"))

        platform_plugin_version = d.pop("platform_plugin_version")

        platform_plugin_expected = d.pop("platform_plugin_expected")

        def _parse_hardening_passed(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        hardening_passed = _parse_hardening_passed(d.pop("hardening_passed", UNSET))

        def _parse_hardening_total(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        hardening_total = _parse_hardening_total(d.pop("hardening_total", UNSET))

        def _parse_hardening_fixable(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        hardening_fixable = _parse_hardening_fixable(d.pop("hardening_fixable", UNSET))

        def _parse_hardening_read_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                hardening_read_at_type_0 = datetime.datetime.fromisoformat(data)

                return hardening_read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        hardening_read_at = _parse_hardening_read_at(d.pop("hardening_read_at", UNSET))

        word_press_snapshot = cls(
            collected_at=collected_at,
            installed=installed,
            core_version=core_version,
            core_update_version=core_update_version,
            core_is_latest=core_is_latest,
            is_multisite=is_multisite,
            plugin_count=plugin_count,
            plugin_active_count=plugin_active_count,
            plugin_update_count=plugin_update_count,
            theme_count=theme_count,
            theme_update_count=theme_update_count,
            active_theme=active_theme,
            admin_count=admin_count,
            inodes_used=inodes_used,
            inodes_limit=inodes_limit,
            collect_error_code=collect_error_code,
            health_status=health_status,
            health_checked_at=health_checked_at,
            health_findings=health_findings,
            database_ok=database_ok,
            core_files_modified=core_files_modified,
            vulnerable_component_count=vulnerable_component_count,
            vulnerability_worst_severity=vulnerability_worst_severity,
            vulnerability_unchecked_count=vulnerability_unchecked_count,
            platform_plugin_version=platform_plugin_version,
            platform_plugin_expected=platform_plugin_expected,
            hardening_passed=hardening_passed,
            hardening_total=hardening_total,
            hardening_fixable=hardening_fixable,
            hardening_read_at=hardening_read_at,
        )

        return word_press_snapshot
