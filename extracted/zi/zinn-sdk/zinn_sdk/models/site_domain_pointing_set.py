from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_domain_pointing_set_own_dns_type_0 import SiteDomainPointingSetOwnDnsType0
    from ..models.site_domain_pointing_set_records_item import SiteDomainPointingSetRecordsItem


T = TypeVar("T", bound="SiteDomainPointingSet")


@_attrs_define
class SiteDomainPointingSet:
    """What the customer must set. Empty lists mean "not applicable".

    Attributes:
        nameservers (list[str]): Always EMPTY on `zone_expired` — the provider deleted the zone, so the old pair no
            longer resolves and a customer who set it would have done real work for nothing.
        records (list[SiteDomainPointingSetRecordsItem]):
        own_dns (None | SiteDomainPointingSetOwnDnsType0 | Unset): The other way to go live: keep the domain's DNS where
            it is and publish these records there. Present on `awaiting_pointing` and `awaiting_record` when the site has a
            server address; null otherwise (and always null for a site a partner moved in, whose own answer is `move`).
            Shown beside the nameserver instruction, never instead of it.
    """

    nameservers: list[str]
    records: list[SiteDomainPointingSetRecordsItem]
    own_dns: None | SiteDomainPointingSetOwnDnsType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_domain_pointing_set_own_dns_type_0 import SiteDomainPointingSetOwnDnsType0  # noqa: PLC0415

        nameservers = self.nameservers

        records = []
        for records_item_data in self.records:
            records_item = records_item_data.to_dict()
            records.append(records_item)

        own_dns: dict[str, Any] | None | Unset
        if isinstance(self.own_dns, Unset):
            own_dns = UNSET
        elif isinstance(self.own_dns, SiteDomainPointingSetOwnDnsType0):
            own_dns = self.own_dns.to_dict()
        else:
            own_dns = self.own_dns

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "nameservers": nameservers,
                "records": records,
            }
        )
        if own_dns is not UNSET:
            field_dict["own_dns"] = own_dns

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_domain_pointing_set_own_dns_type_0 import SiteDomainPointingSetOwnDnsType0  # noqa: PLC0415
        from ..models.site_domain_pointing_set_records_item import SiteDomainPointingSetRecordsItem  # noqa: PLC0415

        d = dict(src_dict)
        nameservers = cast(list[str], d.pop("nameservers"))

        records = []
        _records = d.pop("records")
        for records_item_data in _records:
            records_item = SiteDomainPointingSetRecordsItem.from_dict(records_item_data)

            records.append(records_item)

        def _parse_own_dns(data: object) -> None | SiteDomainPointingSetOwnDnsType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                own_dns_type_0 = SiteDomainPointingSetOwnDnsType0.from_dict(data)

                return own_dns_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteDomainPointingSetOwnDnsType0 | Unset, data)

        own_dns = _parse_own_dns(d.pop("own_dns", UNSET))

        site_domain_pointing_set = cls(
            nameservers=nameservers,
            records=records,
            own_dns=own_dns,
        )

        site_domain_pointing_set.additional_properties = d
        return site_domain_pointing_set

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
