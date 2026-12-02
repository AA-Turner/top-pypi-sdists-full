from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_managed_type_0_data_location import EmailMarketingSenderManagedType0DataLocation
from ..models.email_marketing_sender_managed_type_0_provider import EmailMarketingSenderManagedType0Provider
from ..models.email_marketing_sender_managed_type_0_status import EmailMarketingSenderManagedType0Status

if TYPE_CHECKING:
    from ..models.email_marketing_sender_managed_type_0_ramp import EmailMarketingSenderManagedType0Ramp
    from ..models.email_marketing_sender_managed_type_0_records_item import EmailMarketingSenderManagedType0RecordsItem


T = TypeVar("T", bound="EmailMarketingSenderManagedType0")


@_attrs_define
class EmailMarketingSenderManagedType0:
    """`kind: managed` only (docs/1052 §3.2e): the sending domain at our provider, the DNS records to publish, and its
    warm-up ramp. `held` = the EU route is waiting for approval; the domain is saved and nothing is sent until it opens.
    Null for every other kind.

        Attributes:
            domain (str):
            provider (EmailMarketingSenderManagedType0Provider):
            data_location (EmailMarketingSenderManagedType0DataLocation):
            location_source (str): `auto` (billing country) or `customer` (chosen).
            status (EmailMarketingSenderManagedType0Status):
            held (bool):
            records (list[EmailMarketingSenderManagedType0RecordsItem]):
            reputation_band (str):
            ramp (EmailMarketingSenderManagedType0Ramp):
            verified_at (datetime.datetime | None):
    """

    domain: str
    provider: EmailMarketingSenderManagedType0Provider
    data_location: EmailMarketingSenderManagedType0DataLocation
    location_source: str
    status: EmailMarketingSenderManagedType0Status
    held: bool
    records: list[EmailMarketingSenderManagedType0RecordsItem]
    reputation_band: str
    ramp: EmailMarketingSenderManagedType0Ramp
    verified_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        provider = self.provider.value

        data_location = self.data_location.value

        location_source = self.location_source

        status = self.status.value

        held = self.held

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        reputation_band = self.reputation_band

        ramp = self.ramp.to_dict()

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "provider": provider,
                "data_location": data_location,
                "location_source": location_source,
                "status": status,
                "held": held,
                "records": records,
                "reputation_band": reputation_band,
                "ramp": ramp,
                "verified_at": verified_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender_managed_type_0_ramp import EmailMarketingSenderManagedType0Ramp  # noqa: PLC0415
        from ..models.email_marketing_sender_managed_type_0_records_item import (
            EmailMarketingSenderManagedType0RecordsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        domain = d.pop("domain")

        provider = EmailMarketingSenderManagedType0Provider(d.pop("provider"))

        data_location = EmailMarketingSenderManagedType0DataLocation(d.pop("data_location"))

        location_source = d.pop("location_source")

        status = EmailMarketingSenderManagedType0Status(d.pop("status"))

        held = d.pop("held")

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = EmailMarketingSenderManagedType0RecordsItem.from_dict(records_item_data)

            records.append(records_item)

        reputation_band = d.pop("reputation_band")

        ramp = EmailMarketingSenderManagedType0Ramp.from_dict(d.pop("ramp"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        email_marketing_sender_managed_type_0 = cls(
            domain=domain,
            provider=provider,
            data_location=data_location,
            location_source=location_source,
            status=status,
            held=held,
            records=records,
            reputation_band=reputation_band,
            ramp=ramp,
            verified_at=verified_at,
        )

        email_marketing_sender_managed_type_0.additional_properties = d
        return email_marketing_sender_managed_type_0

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
