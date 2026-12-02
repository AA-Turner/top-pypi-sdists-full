from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agency_seo_overview_summary_credits import AgencySeoOverviewSummaryCredits
    from ..models.agency_seo_overview_summary_totals import AgencySeoOverviewSummaryTotals


T = TypeVar("T", bound="AgencySeoOverviewSummary")


@_attrs_define
class AgencySeoOverviewSummary:
    """
    Attributes:
        org_id (UUID):
        currency (str):
        credits_ (AgencySeoOverviewSummaryCredits):
        totals (AgencySeoOverviewSummaryTotals):
    """

    org_id: UUID
    currency: str
    credits_: AgencySeoOverviewSummaryCredits
    totals: AgencySeoOverviewSummaryTotals
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        currency = self.currency

        credits_ = self.credits_.to_dict()

        totals = self.totals.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "currency": currency,
                "credits": credits_,
                "totals": totals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_seo_overview_summary_credits import AgencySeoOverviewSummaryCredits  # noqa: PLC0415
        from ..models.agency_seo_overview_summary_totals import AgencySeoOverviewSummaryTotals  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        currency = d.pop("currency")

        credits_ = AgencySeoOverviewSummaryCredits.from_dict(d.pop("credits"))

        totals = AgencySeoOverviewSummaryTotals.from_dict(d.pop("totals"))

        agency_seo_overview_summary = cls(
            org_id=org_id,
            currency=currency,
            credits_=credits_,
            totals=totals,
        )

        agency_seo_overview_summary.additional_properties = d
        return agency_seo_overview_summary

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
