from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_origin_host_mode import SiteOriginHostMode

if TYPE_CHECKING:
    from ..models.site_origin_host_record import SiteOriginHostRecord


T = TypeVar("T", bound="SiteOriginHost")


@_attrs_define
class SiteOriginHost:
    """Where a hostname-only CDN pulls this site from. `hostname` is empty until one is in force; `record` is what a
    customer who runs their own DNS adds.

        Attributes:
            needed (bool): Whether the site's current CDN needs a hostname origin.
            hostname (str): The origin hostname in force, or empty.
            mode (SiteOriginHostMode): `own_dns` we write it on the site's domain; `customer_dns` the customer added it;
                `origin_domain` the neutral fallback name.
            address (str): The origin server address the hostname must answer with.
            verified_at (datetime.datetime | None): When public DNS last answered the hostname with `address`.
            record (SiteOriginHostRecord):
    """

    needed: bool
    hostname: str
    mode: SiteOriginHostMode
    address: str
    verified_at: datetime.datetime | None
    record: SiteOriginHostRecord
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        needed = self.needed

        hostname = self.hostname

        mode = self.mode.value

        address = self.address

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        record = self.record.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "needed": needed,
                "hostname": hostname,
                "mode": mode,
                "address": address,
                "verified_at": verified_at,
                "record": record,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_origin_host_record import SiteOriginHostRecord  # noqa: PLC0415

        d = dict(src_dict)
        needed = d.pop("needed")

        hostname = d.pop("hostname")

        mode = SiteOriginHostMode(d.pop("mode"))

        address = d.pop("address")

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

        record = SiteOriginHostRecord.from_dict(d.pop("record"))

        site_origin_host = cls(
            needed=needed,
            hostname=hostname,
            mode=mode,
            address=address,
            verified_at=verified_at,
            record=record,
        )

        site_origin_host.additional_properties = d
        return site_origin_host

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
