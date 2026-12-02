from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.dns_soa_record import DnsSoaRecord


T = TypeVar("T", bound="DnsSoa")


@_attrs_define
class DnsSoa:
    """A zone's SOA as its authoritative nameservers serve it (read-only).

    Attributes:
        nameservers (list[str]): The nameservers that were asked. Example: ['ns1.zinndigital.com',
            'ns2.zinndigital.com'].
        soa (DnsSoaRecord | None):
    """

    nameservers: list[str]
    soa: DnsSoaRecord | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.dns_soa_record import DnsSoaRecord  # noqa: PLC0415

        nameservers = self.nameservers

        soa: dict[str, Any] | None
        if isinstance(self.soa, DnsSoaRecord):
            soa = self.soa.to_dict()
        else:
            soa = self.soa

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "nameservers": nameservers,
                "soa": soa,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_soa_record import DnsSoaRecord  # noqa: PLC0415

        d = dict(src_dict)
        nameservers = cast(list[str], d.pop("nameservers"))

        def _parse_soa(data: object) -> DnsSoaRecord | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                soa_type_0 = DnsSoaRecord.from_dict(data)

                return soa_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DnsSoaRecord | None, data)

        soa = _parse_soa(d.pop("soa"))

        dns_soa = cls(
            nameservers=nameservers,
            soa=soa,
        )

        dns_soa.additional_properties = d
        return dns_soa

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
