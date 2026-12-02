from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainSearchRequest")


@_attrs_define
class DomainSearchRequest:
    """
    Attributes:
        query (str): A bare name (`acme`) checked across `tlds`, or a full FQDN (`acme.com`). Example: acme.
        tlds (list[str] | Unset): TLDs to check a bare name against. Ignored for a dotted query. Omitted, a bare name
            expands to the catalogue's most popular extensions — the top ten on the public endpoint and the top twenty-five
            on this one — and NOT to every offered extension, which is 2,000+ and exceeds the per-request candidate cap.
            Example: ['com', 'net', 'io'].
    """

    query: str
    tlds: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        query = self.query

        tlds: list[str] | Unset = UNSET
        if not isinstance(self.tlds, Unset):
            tlds = self.tlds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "query": query,
            }
        )
        if tlds is not UNSET:
            field_dict["tlds"] = tlds

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        query = d.pop("query")

        tlds = cast(list[str], d.pop("tlds", UNSET))

        domain_search_request = cls(
            query=query,
            tlds=tlds,
        )

        domain_search_request.additional_properties = d
        return domain_search_request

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
