from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSiteFixAppliedRequest")


@_attrs_define
class PartnerSiteFixAppliedRequest:
    """
    Attributes:
        ok (bool):
        error (str | Unset):
    """

    ok: bool
    error: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        error = self.error

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "ok": ok,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        error = d.pop("error", UNSET)

        partner_site_fix_applied_request = cls(
            ok=ok,
            error=error,
        )

        return partner_site_fix_applied_request
