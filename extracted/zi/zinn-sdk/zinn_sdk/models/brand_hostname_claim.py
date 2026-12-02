from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.brand_dns_record import BrandDnsRecord


T = TypeVar("T", bound="BrandHostnameClaim")


@_attrs_define
class BrandHostnameClaim:
    """A hostname you asked for and have not yet proven you control (za-24). Publish the TXT record in `records` (purpose
    `ownership`) in the hostname's own DNS zone.

        Attributes:
            hostname (str):
            claimed_at (datetime.datetime | None):
            records (list[BrandDnsRecord]):
    """

    hostname: str
    claimed_at: datetime.datetime | None
    records: list[BrandDnsRecord]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        claimed_at: None | str
        if isinstance(self.claimed_at, datetime.datetime):
            claimed_at = self.claimed_at.isoformat()
        else:
            claimed_at = self.claimed_at

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "claimed_at": claimed_at,
                "records": records,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_dns_record import BrandDnsRecord  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        def _parse_claimed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                claimed_at_type_0 = datetime.datetime.fromisoformat(data)

                return claimed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        claimed_at = _parse_claimed_at(d.pop("claimed_at"))

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = BrandDnsRecord.from_dict(records_item_data)

            records.append(records_item)

        brand_hostname_claim = cls(
            hostname=hostname,
            claimed_at=claimed_at,
            records=records,
        )

        brand_hostname_claim.additional_properties = d
        return brand_hostname_claim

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
