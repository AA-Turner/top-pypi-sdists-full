from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_quota_disk_allowance_authority import SiteQuotaDiskAllowanceAuthority
from ..models.site_quota_inodes_allowance_authority import SiteQuotaInodesAllowanceAuthority
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteQuota")


@_attrs_define
class SiteQuota:
    """
    Attributes:
        disk_used_mb (int | None): Disk in use, in MB, that counts toward the limit. Null when the platform reports no
            figures. Our own WordPress plugins are not included (see `own_plugins_mb`).
        disk_limit_mb (int | None): The enforced disk ceiling in MB, or null when no cap is enforced. On our fleet this
            is the hard limit `setquota` applies — the number at which the kernel starts refusing writes, not the soft
            warning threshold.
        inodes_used (int | None): Files and directories in use that count toward the limit (our own WordPress plugins
            are not included; see `own_plugins_inodes`).
        inodes_limit (int | None): The enforced inode ceiling, or null when none is. A site can exhaust this while well
            under its disk cap — a WordPress install with a large media library or an unbounded cache directory is the usual
            way — and the failure looks like a disk error to the customer, which is why it is reported separately.
        db_used_mb (int | None): Total size of the site's database, in MB.
        db_limit_mb (int | None): The site's database allowance in MB (W43-78). No server can hold a database to a size,
            so this is NOT a ceiling written to the box: it is the per-site limit the platform sweeps against, freezing the
            site when it is exceeded (400 MB on the PBN line, V1 parity). `null` when the site has no database limit row, or
            the platform reports no quota for it at all.
        disk_allowance_gb (int | None): What the site's plan **grants**, in GB — as opposed to `disk_limit_mb`, which is
            what the box is enforcing right now. They agree on a healthy site; a gap between them is the only visible sign
            that the quota write did not run or did not finish, which is why both are reported.
            Three states, never two (#2458): **`-1` means UNLIMITED** — a promise the plan makes, which a surface must say
            out loud; a positive integer is a real ceiling; and **`null` means nobody stated one**, which is not an offer of
            anything. Never zero. This field described `-1` as `null` until 2026-08-16, which left 44 live plans — 42 of
            them the Footprint-Free line — rendering "no limit set" on a product sold as Unlimited.
        inodes_allowance (int | None): The file-and-directory allowance the site's plan grants. Null when the plan
            states none — which is **every managed hosting plan**, because this platform models no inode limit at any level,
            so a surface renders it as *not applicable* rather than as a number. On our own fleet it is a real, kernel-
            enforced ceiling and the matching `inodes_limit` should equal it.
        disk_allowance_authority (SiteQuotaDiskAllowanceAuthority): **Who decides this site's disk ceiling**, and
            therefore how to read a gap between `disk_allowance_gb` and `disk_limit_mb` (D10470).
            `plan` — the plan's grant is authoritative, so a gap means the quota write has not landed: something is pending
            and the customer should expect it to resolve. `per_site` — the plan does not state this dimension for this site,
            so a gap is **normal and permanent**, not a pending job. Owner ruling 2026-08-16: on our own fleet disk and
            inodes are per-site resources set per site, regardless of how many site slots a plan carries.
            ⛔ Without this field a surface cannot tell the two apart, and the Storage card told every customer the first
            story — offering a wait and then a support ticket for a system working exactly as ruled. Read live on production
            before this existed.
        inodes_allowance_authority (SiteQuotaInodesAllowanceAuthority): The same question for the file-and-directory
            ceiling. See `disk_allowance_authority`; the two are answered by one predicate so the write path and this read
            path cannot drift (#2542).
        own_plugins_mb (int | None | Unset): MB held by our own WordPress plugins on this site, which do NOT count
            toward the disk limit (owner ruling 2026-10-01). Only a plugin folder whose files are exactly a build we
            published is counted here; a folder merely named like one of ours counts toward the limit as usual. The enforced
            ceiling is raised by this amount so the room is real. Null when not measured.
        own_plugins_inodes (int | None | Unset): Files and directories of our own WordPress plugins on this site, which
            do NOT count toward the file (inode) limit. Same verification as `own_plugins_mb`.
        own_plugins (list[str] | Unset): The plugin folders that were verified as ours and are not counted.
    """

    disk_used_mb: int | None
    disk_limit_mb: int | None
    inodes_used: int | None
    inodes_limit: int | None
    db_used_mb: int | None
    db_limit_mb: int | None
    disk_allowance_gb: int | None
    inodes_allowance: int | None
    disk_allowance_authority: SiteQuotaDiskAllowanceAuthority
    inodes_allowance_authority: SiteQuotaInodesAllowanceAuthority
    own_plugins_mb: int | None | Unset = UNSET
    own_plugins_inodes: int | None | Unset = UNSET
    own_plugins: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        disk_used_mb: int | None
        disk_used_mb = self.disk_used_mb

        disk_limit_mb: int | None
        disk_limit_mb = self.disk_limit_mb

        inodes_used: int | None
        inodes_used = self.inodes_used

        inodes_limit: int | None
        inodes_limit = self.inodes_limit

        db_used_mb: int | None
        db_used_mb = self.db_used_mb

        db_limit_mb: int | None
        db_limit_mb = self.db_limit_mb

        disk_allowance_gb: int | None
        disk_allowance_gb = self.disk_allowance_gb

        inodes_allowance: int | None
        inodes_allowance = self.inodes_allowance

        disk_allowance_authority = self.disk_allowance_authority.value

        inodes_allowance_authority = self.inodes_allowance_authority.value

        own_plugins_mb: int | None | Unset
        if isinstance(self.own_plugins_mb, Unset):
            own_plugins_mb = UNSET
        else:
            own_plugins_mb = self.own_plugins_mb

        own_plugins_inodes: int | None | Unset
        if isinstance(self.own_plugins_inodes, Unset):
            own_plugins_inodes = UNSET
        else:
            own_plugins_inodes = self.own_plugins_inodes

        own_plugins: list[str] | Unset = UNSET
        if not isinstance(self.own_plugins, Unset):
            own_plugins = self.own_plugins

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "disk_used_mb": disk_used_mb,
                "disk_limit_mb": disk_limit_mb,
                "inodes_used": inodes_used,
                "inodes_limit": inodes_limit,
                "db_used_mb": db_used_mb,
                "db_limit_mb": db_limit_mb,
                "disk_allowance_gb": disk_allowance_gb,
                "inodes_allowance": inodes_allowance,
                "disk_allowance_authority": disk_allowance_authority,
                "inodes_allowance_authority": inodes_allowance_authority,
            }
        )
        if own_plugins_mb is not UNSET:
            field_dict["own_plugins_mb"] = own_plugins_mb
        if own_plugins_inodes is not UNSET:
            field_dict["own_plugins_inodes"] = own_plugins_inodes
        if own_plugins is not UNSET:
            field_dict["own_plugins"] = own_plugins

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_disk_used_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_used_mb = _parse_disk_used_mb(d.pop("disk_used_mb"))

        def _parse_disk_limit_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_limit_mb = _parse_disk_limit_mb(d.pop("disk_limit_mb"))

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

        def _parse_db_used_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        db_used_mb = _parse_db_used_mb(d.pop("db_used_mb"))

        def _parse_db_limit_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        db_limit_mb = _parse_db_limit_mb(d.pop("db_limit_mb"))

        def _parse_disk_allowance_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_allowance_gb = _parse_disk_allowance_gb(d.pop("disk_allowance_gb"))

        def _parse_inodes_allowance(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        inodes_allowance = _parse_inodes_allowance(d.pop("inodes_allowance"))

        disk_allowance_authority = SiteQuotaDiskAllowanceAuthority(d.pop("disk_allowance_authority"))

        inodes_allowance_authority = SiteQuotaInodesAllowanceAuthority(d.pop("inodes_allowance_authority"))

        def _parse_own_plugins_mb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        own_plugins_mb = _parse_own_plugins_mb(d.pop("own_plugins_mb", UNSET))

        def _parse_own_plugins_inodes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        own_plugins_inodes = _parse_own_plugins_inodes(d.pop("own_plugins_inodes", UNSET))

        own_plugins = cast(list[str], d.pop("own_plugins", UNSET))

        site_quota = cls(
            disk_used_mb=disk_used_mb,
            disk_limit_mb=disk_limit_mb,
            inodes_used=inodes_used,
            inodes_limit=inodes_limit,
            db_used_mb=db_used_mb,
            db_limit_mb=db_limit_mb,
            disk_allowance_gb=disk_allowance_gb,
            inodes_allowance=inodes_allowance,
            disk_allowance_authority=disk_allowance_authority,
            inodes_allowance_authority=inodes_allowance_authority,
            own_plugins_mb=own_plugins_mb,
            own_plugins_inodes=own_plugins_inodes,
            own_plugins=own_plugins,
        )

        site_quota.additional_properties = d
        return site_quota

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
