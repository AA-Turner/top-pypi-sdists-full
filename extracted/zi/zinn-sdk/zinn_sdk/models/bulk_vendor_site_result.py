from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="BulkVendorSiteResult")


@_attrs_define
class BulkVendorSiteResult:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str): The site's primary domain, or empty when the site was not readable.
        ok (bool): The upstream platform's own acknowledgement for this site — never our optimism.
        detail (str): Why, when `ok` is false. Empty on success.
        result (Any | Unset): Whatever the platform returned for this site — a malware report, a sitemap record, or
            `true`. ⚠️ Deliberately untyped: the shape differs per operation, and a union here would either drop fields or
            claim ones that are absent.
    """

    site_id: UUID
    domain: str
    ok: bool
    detail: str
    result: Any | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        domain = self.domain

        ok = self.ok

        detail = self.detail

        result = self.result

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "domain": domain,
                "ok": ok,
                "detail": detail,
            }
        )
        if result is not UNSET:
            field_dict["result"] = result

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        ok = d.pop("ok")

        detail = d.pop("detail")

        result = d.pop("result", UNSET)

        bulk_vendor_site_result = cls(
            site_id=site_id,
            domain=domain,
            ok=ok,
            detail=detail,
            result=result,
        )

        return bulk_vendor_site_result
