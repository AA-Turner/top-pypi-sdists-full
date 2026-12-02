from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_campaign_offering_source import AdsCampaignOfferingSource

T = TypeVar("T", bound="AdsCampaignOffering")


@_attrs_define
class AdsCampaignOffering:
    """
    Attributes:
        connection_id (UUID):
        campaign_id (str):
        offering_id (None | UUID):
        source (AdsCampaignOfferingSource):
    """

    connection_id: UUID
    campaign_id: str
    offering_id: None | UUID
    source: AdsCampaignOfferingSource
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        campaign_id = self.campaign_id

        offering_id: None | str
        if isinstance(self.offering_id, UUID):
            offering_id = str(self.offering_id)
        else:
            offering_id = self.offering_id

        source = self.source.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "campaign_id": campaign_id,
                "offering_id": offering_id,
                "source": source,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        campaign_id = d.pop("campaign_id")

        def _parse_offering_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                offering_id_type_0 = UUID(data)

                return offering_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        offering_id = _parse_offering_id(d.pop("offering_id"))

        source = AdsCampaignOfferingSource(d.pop("source"))

        ads_campaign_offering = cls(
            connection_id=connection_id,
            campaign_id=campaign_id,
            offering_id=offering_id,
            source=source,
        )

        ads_campaign_offering.additional_properties = d
        return ads_campaign_offering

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
