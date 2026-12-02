from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_account_site_funding import SeoAccountSiteFunding
from ..models.visibility_audit_kind import VisibilityAuditKind

T = TypeVar("T", bound="SeoAccountSite")


@_attrs_define
class SeoAccountSite:
    """
    Attributes:
        target_id (UUID):
        domain (str):
        funding (SeoAccountSiteFunding):
        kinds (list[VisibilityAuditKind]):
        monthly_spend_cap_micros (int | None):
        spent_this_month_micros (int):
        cap_remaining_micros (int | None):
    """

    target_id: UUID
    domain: str
    funding: SeoAccountSiteFunding
    kinds: list[VisibilityAuditKind]
    monthly_spend_cap_micros: int | None
    spent_this_month_micros: int
    cap_remaining_micros: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target_id = str(self.target_id)

        domain = self.domain

        funding = self.funding.value

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        monthly_spend_cap_micros: int | None
        monthly_spend_cap_micros = self.monthly_spend_cap_micros

        spent_this_month_micros = self.spent_this_month_micros

        cap_remaining_micros: int | None
        cap_remaining_micros = self.cap_remaining_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_id": target_id,
                "domain": domain,
                "funding": funding,
                "kinds": kinds,
                "monthly_spend_cap_micros": monthly_spend_cap_micros,
                "spent_this_month_micros": spent_this_month_micros,
                "cap_remaining_micros": cap_remaining_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target_id = UUID(d.pop("target_id"))

        domain = d.pop("domain")

        funding = SeoAccountSiteFunding(d.pop("funding"))

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = VisibilityAuditKind(kinds_item_data)

            kinds.append(kinds_item)

        def _parse_monthly_spend_cap_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_spend_cap_micros = _parse_monthly_spend_cap_micros(d.pop("monthly_spend_cap_micros"))

        spent_this_month_micros = d.pop("spent_this_month_micros")

        def _parse_cap_remaining_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cap_remaining_micros = _parse_cap_remaining_micros(d.pop("cap_remaining_micros"))

        seo_account_site = cls(
            target_id=target_id,
            domain=domain,
            funding=funding,
            kinds=kinds,
            monthly_spend_cap_micros=monthly_spend_cap_micros,
            spent_this_month_micros=spent_this_month_micros,
            cap_remaining_micros=cap_remaining_micros,
        )

        seo_account_site.additional_properties = d
        return seo_account_site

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
