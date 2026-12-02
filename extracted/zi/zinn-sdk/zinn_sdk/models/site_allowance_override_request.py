from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteAllowanceOverrideRequest")


@_attrs_define
class SiteAllowanceOverrideRequest:
    """⛔ **An absent key and an explicit `null` are different states and both are meaningful**: absent means *leave that
    allowance as it is*, `null` means *stop overriding it*. At least one allowance must be named — to remove the
    override entirely, `DELETE` the resource instead.

        Attributes:
            reason (str): ⛔ Required. An override with no reason is indistinguishable from a mistake six months later, and
                the person who could explain it has left the conversation. It is recorded on the row and in the audit entry.
                Example: Migrating a large media library; agreed with the customer until 1 Oct..
            disk_gb (int | None | Unset): The disk ceiling to hold this site to, in GB. `null` clears the override of it.
            inodes (int | None | Unset): The file-and-directory ceiling to hold this site to. `null` clears the override of
                it, returning the site to what its plan grants.
    """

    reason: str
    disk_gb: int | None | Unset = UNSET
    inodes: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        disk_gb: int | None | Unset
        if isinstance(self.disk_gb, Unset):
            disk_gb = UNSET
        else:
            disk_gb = self.disk_gb

        inodes: int | None | Unset
        if isinstance(self.inodes, Unset):
            inodes = UNSET
        else:
            inodes = self.inodes

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "reason": reason,
            }
        )
        if disk_gb is not UNSET:
            field_dict["disk_gb"] = disk_gb
        if inodes is not UNSET:
            field_dict["inodes"] = inodes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        def _parse_disk_gb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_gb = _parse_disk_gb(d.pop("disk_gb", UNSET))

        def _parse_inodes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        inodes = _parse_inodes(d.pop("inodes", UNSET))

        site_allowance_override_request = cls(
            reason=reason,
            disk_gb=disk_gb,
            inodes=inodes,
        )

        return site_allowance_override_request
