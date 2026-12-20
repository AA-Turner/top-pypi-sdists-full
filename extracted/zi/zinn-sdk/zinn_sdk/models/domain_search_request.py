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
        query (str): A bare name (`acme`) checked across `tlds`, or a full FQDN (`acme.com`). A Unicode name
            (`neonkoşusu`) is checked and returned as its IDNA A-label (`xn--neonkousu-52b.com`); the dashboard shows it in
            Unicode. Example: acme.
        tlds (list[str] | Unset): TLDs to check a bare name against. Ignored for a dotted query. Omitted, a bare name
            expands to the catalogue's most popular extensions — the top ten on the public endpoint and the top twenty-five
            on this one — and NOT to every offered extension, which is 2,000+ and exceeds the per-request candidate cap.
            Example: ['com', 'net', 'io'].
        include_alternatives (bool | Unset): For a full FQDN (`acme.com`) also check the same name on up to ten other
            common endings (`acme.net`, `acme.org`, … in the catalogue's ranking), listed after the typed name. No effect on
            a bare name, on a subdomain, or when `tlds` is given. Off by default so a caller re-checking one name before
            paying waits on one answer. Default: False.
    """

    query: str
    tlds: list[str] | Unset = UNSET
    include_alternatives: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        query = self.query

        tlds: list[str] | Unset = UNSET
        if not isinstance(self.tlds, Unset):
            tlds = self.tlds

        include_alternatives = self.include_alternatives

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "query": query,
            }
        )
        if tlds is not UNSET:
            field_dict["tlds"] = tlds
        if include_alternatives is not UNSET:
            field_dict["include_alternatives"] = include_alternatives

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        query = d.pop("query")

        tlds = cast(list[str], d.pop("tlds", UNSET))

        include_alternatives = d.pop("include_alternatives", UNSET)

        domain_search_request = cls(
            query=query,
            tlds=tlds,
            include_alternatives=include_alternatives,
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
