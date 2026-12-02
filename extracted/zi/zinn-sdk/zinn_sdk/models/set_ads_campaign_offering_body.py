from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAdsCampaignOfferingBody")


@_attrs_define
class SetAdsCampaignOfferingBody:
    """
    Attributes:
        connection_id (UUID):
        campaign_id (str):
        campaign_name (str | Unset):
        offering_id (None | Unset | UUID):
    """

    connection_id: UUID
    campaign_id: str
    campaign_name: str | Unset = UNSET
    offering_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        campaign_id = self.campaign_id

        campaign_name = self.campaign_name

        offering_id: None | str | Unset
        if isinstance(self.offering_id, Unset):
            offering_id = UNSET
        elif isinstance(self.offering_id, UUID):
            offering_id = str(self.offering_id)
        else:
            offering_id = self.offering_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "campaign_id": campaign_id,
            }
        )
        if campaign_name is not UNSET:
            field_dict["campaign_name"] = campaign_name
        if offering_id is not UNSET:
            field_dict["offering_id"] = offering_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        campaign_id = d.pop("campaign_id")

        campaign_name = d.pop("campaign_name", UNSET)

        def _parse_offering_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                offering_id_type_0 = UUID(data)

                return offering_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        offering_id = _parse_offering_id(d.pop("offering_id", UNSET))

        set_ads_campaign_offering_body = cls(
            connection_id=connection_id,
            campaign_id=campaign_id,
            campaign_name=campaign_name,
            offering_id=offering_id,
        )

        set_ads_campaign_offering_body.additional_properties = d
        return set_ads_campaign_offering_body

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
