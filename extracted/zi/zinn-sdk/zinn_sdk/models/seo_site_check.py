from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_site_check_currency import SeoSiteCheckCurrency
from ..models.seo_site_check_kind import SeoSiteCheckKind
from ..models.seo_site_check_status import SeoSiteCheckStatus

if TYPE_CHECKING:
    from ..models.seo_site_check_result import SeoSiteCheckResult


T = TypeVar("T", bound="SeoSiteCheck")


@_attrs_define
class SeoSiteCheck:
    """
    Attributes:
        id (UUID):
        kind (SeoSiteCheckKind):
        url (str):
        status (SeoSiteCheckStatus):
        result (SeoSiteCheckResult): Cloak: `verdict` (`same`, `differs`, `cloaked`, `unreadable`), `signals`,
            `similarity_bps`, `spam_terms_for_bot`, `extra_link_hosts_for_bot`, `visitor`, `googlebot`, `limits`. Lab:
            `performance`, `accessibility`, `best_practices`, `seo` (0-100), `lcp_ms`, `cls_milli`, `inp_ms`, `ttfb_ms`,
            `fcp_ms`, `opportunities`; `free_reason` when it cost nothing.
        error (str):
        spent_micros (int): Net Zinn® credits taken, read from the ledger.
        currency (SeoSiteCheckCurrency):
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    kind: SeoSiteCheckKind
    url: str
    status: SeoSiteCheckStatus
    result: SeoSiteCheckResult
    error: str
    spent_micros: int
    currency: SeoSiteCheckCurrency
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        url = self.url

        status = self.status.value

        result = self.result.to_dict()

        error = self.error

        spent_micros = self.spent_micros

        currency = self.currency.value

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "url": url,
                "status": status,
                "result": result,
                "error": error,
                "spent_micros": spent_micros,
                "currency": currency,
                "created_at": created_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_site_check_result import SeoSiteCheckResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SeoSiteCheckKind(d.pop("kind"))

        url = d.pop("url")

        status = SeoSiteCheckStatus(d.pop("status"))

        result = SeoSiteCheckResult.from_dict(d.pop("result"))

        error = d.pop("error")

        spent_micros = d.pop("spent_micros")

        currency = SeoSiteCheckCurrency(d.pop("currency"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        seo_site_check = cls(
            id=id,
            kind=kind,
            url=url,
            status=status,
            result=result,
            error=error,
            spent_micros=spent_micros,
            currency=currency,
            created_at=created_at,
            finished_at=finished_at,
        )

        seo_site_check.additional_properties = d
        return seo_site_check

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
