from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminVoidUnbuiltComputeServerBody")


@_attrs_define
class AdminVoidUnbuiltComputeServerBody:
    """
    Attributes:
        reason (str): Why staff voided the server (stored in the audit row).
        allow_fenced_org (bool | Unset): Required to void a server in a fenced organisation. Default: False.
    """

    reason: str
    allow_fenced_org: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        allow_fenced_org = self.allow_fenced_org

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "reason": reason,
            }
        )
        if allow_fenced_org is not UNSET:
            field_dict["allow_fenced_org"] = allow_fenced_org

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        allow_fenced_org = d.pop("allow_fenced_org", UNSET)

        admin_void_unbuilt_compute_server_body = cls(
            reason=reason,
            allow_fenced_org=allow_fenced_org,
        )

        return admin_void_unbuilt_compute_server_body
