from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.start_ads_history_import_body_revenue_source import StartAdsHistoryImportBodyRevenueSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_history_thresholds_input import AdsHistoryThresholdsInput


T = TypeVar("T", bound="StartAdsHistoryImportBody")


@_attrs_define
class StartAdsHistoryImportBody:
    """
    Attributes:
        org_id (UUID | Unset):
        source_connection_id (str | Unset): The older connection (uuid); empty = revenue only.
        revenue_source (StartAdsHistoryImportBodyRevenueSource | Unset):  Default:
            StartAdsHistoryImportBodyRevenueSource.FIRST_PARTY.
        csv (str | Unset):
        thresholds (AdsHistoryThresholdsInput | Unset): Any of the thresholds (the rest keep their Recommended value),
            or `{reset: true}` for the defaults.
    """

    org_id: UUID | Unset = UNSET
    source_connection_id: str | Unset = UNSET
    revenue_source: StartAdsHistoryImportBodyRevenueSource | Unset = StartAdsHistoryImportBodyRevenueSource.FIRST_PARTY
    csv: str | Unset = UNSET
    thresholds: AdsHistoryThresholdsInput | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        source_connection_id = self.source_connection_id

        revenue_source: str | Unset = UNSET
        if not isinstance(self.revenue_source, Unset):
            revenue_source = self.revenue_source.value

        csv = self.csv

        thresholds: dict[str, Any] | Unset = UNSET
        if not isinstance(self.thresholds, Unset):
            thresholds = self.thresholds.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if source_connection_id is not UNSET:
            field_dict["source_connection_id"] = source_connection_id
        if revenue_source is not UNSET:
            field_dict["revenue_source"] = revenue_source
        if csv is not UNSET:
            field_dict["csv"] = csv
        if thresholds is not UNSET:
            field_dict["thresholds"] = thresholds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_history_thresholds_input import AdsHistoryThresholdsInput  # noqa: PLC0415

        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        source_connection_id = d.pop("source_connection_id", UNSET)

        _revenue_source = d.pop("revenue_source", UNSET)
        revenue_source: StartAdsHistoryImportBodyRevenueSource | Unset
        if isinstance(_revenue_source, Unset):
            revenue_source = UNSET
        else:
            revenue_source = StartAdsHistoryImportBodyRevenueSource(_revenue_source)

        csv = d.pop("csv", UNSET)

        _thresholds = d.pop("thresholds", UNSET)
        thresholds: AdsHistoryThresholdsInput | Unset
        if isinstance(_thresholds, Unset):
            thresholds = UNSET
        else:
            thresholds = AdsHistoryThresholdsInput.from_dict(_thresholds)

        start_ads_history_import_body = cls(
            org_id=org_id,
            source_connection_id=source_connection_id,
            revenue_source=revenue_source,
            csv=csv,
            thresholds=thresholds,
        )

        start_ads_history_import_body.additional_properties = d
        return start_ads_history_import_body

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
