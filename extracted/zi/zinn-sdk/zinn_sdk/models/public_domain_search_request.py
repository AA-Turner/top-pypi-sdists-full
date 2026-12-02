from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicDomainSearchRequest")


@_attrs_define
class PublicDomainSearchRequest:
    """
    Attributes:
        query (str): A base name (`acme`) checked across `tlds`, or one full FQDN (`acme.com`).
        tlds (list[str] | Unset): Extensions to check the base name against. **At most 5** — each miss is a paid
            registrar lookup made for an anonymous visitor, and asking for more is a `422`, not a truncated answer. Omit it
            (which is what the marketplace site does) and the base name is checked across the curated default set — **`.com`
            `.net` `.org` `.io` `.co`**, in that order. The default is a contract, not an implementation detail: it is
            inside the 5-extension limit by construction, so omitting `tlds` can never be rejected for asking too much.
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

        public_domain_search_request = cls(
            query=query,
            tlds=tlds,
        )

        public_domain_search_request.additional_properties = d
        return public_domain_search_request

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
