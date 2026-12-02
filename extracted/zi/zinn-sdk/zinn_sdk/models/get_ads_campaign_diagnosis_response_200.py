from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_ads_campaign_diagnosis_response_200_state import GetAdsCampaignDiagnosisResponse200State

if TYPE_CHECKING:
    from ..models.ads_campaign_diagnosis import AdsCampaignDiagnosis


T = TypeVar("T", bound="GetAdsCampaignDiagnosisResponse200")


@_attrs_define
class GetAdsCampaignDiagnosisResponse200:
    """
    Attributes:
        data (list[AdsCampaignDiagnosis]):
        state (GetAdsCampaignDiagnosisResponse200State):
        currency (str): ISO 4217 code of the account.
        read_at (datetime.datetime | None):
    """

    data: list[AdsCampaignDiagnosis]
    state: GetAdsCampaignDiagnosisResponse200State
    currency: str
    read_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        state = self.state.value

        currency = self.currency

        read_at: None | str
        if isinstance(self.read_at, datetime.datetime):
            read_at = self.read_at.isoformat()
        else:
            read_at = self.read_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "state": state,
                "currency": currency,
                "read_at": read_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_campaign_diagnosis import AdsCampaignDiagnosis  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsCampaignDiagnosis.from_dict(data_item_data)

            data.append(data_item)

        state = GetAdsCampaignDiagnosisResponse200State(d.pop("state"))

        currency = d.pop("currency")

        def _parse_read_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                read_at_type_0 = datetime.datetime.fromisoformat(data)

                return read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        read_at = _parse_read_at(d.pop("read_at"))

        get_ads_campaign_diagnosis_response_200 = cls(
            data=data,
            state=state,
            currency=currency,
            read_at=read_at,
        )

        get_ads_campaign_diagnosis_response_200.additional_properties = d
        return get_ads_campaign_diagnosis_response_200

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
